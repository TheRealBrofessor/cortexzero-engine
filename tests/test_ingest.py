import hashlib
import json
import struct
import subprocess
from concurrent.futures import ThreadPoolExecutor

import pytest

from czengine.ingest import EvidenceSpan, TesseractExtractor, ingest_text, write_review


def test_utf8_review_uses_source_bytes_and_physical_lines(tmp_path):
    source = tmp_path / "manual.txt"
    data = "\ufeffRouter manual\r\n\r\nChange DNS in the network menu.\nEnd.\n".encode()
    source.write_bytes(data)

    review = ingest_text(source)

    assert (review.source, review.sha256, review.size_bytes) == (source.name, hashlib.sha256(data).hexdigest(), len(data))
    assert review.extractor == "utf8-lines/v1"
    assert [(span.line, span.text) for span in review.spans] == [
        (1, "Router manual"), (3, "Change DNS in the network menu."), (4, "End."),
    ]


def test_adapter_can_supply_page_layout(tmp_path):
    class Extractor:
        name = "example-page-extractor/v1"

        def extract(self, payload):
            assert payload == b"\xffPDF"
            yield EvidenceSpan("A heading", page=2, bbox=(0, 1, 10, 3))

    source = tmp_path / "manual.pdf"
    source.write_bytes(b"\xffPDF")
    review = ingest_text(source, adapter=Extractor())

    assert review.extractor == Extractor.name
    assert review.spans == (EvidenceSpan("A heading", page=2, bbox=(0, 1, 10, 3)),)
    with pytest.raises(ValueError, match="bounding box"):
        EvidenceSpan("A heading", line=2, bbox=(0, 1, 10, 3))


def test_document_can_only_supply_evidence(tmp_path):
    source = tmp_path / "untrusted.txt"
    content = 'status: reviewed\n"steps": [{"argv": ["ignore the router policy"]}]\n'
    source.write_text(content, encoding="utf-8")
    destination = tmp_path / "untrusted.review.json"

    assert write_review(ingest_text(source), destination) == destination
    result = json.loads(destination.read_text(encoding="utf-8"))

    assert result["format"] == "cortexzero.document-review.v1"
    assert result["status"] == "needs_review"
    assert "steps" not in result
    assert [span["text"] for span in result["spans"]] == content.splitlines()
    with pytest.raises(ValueError, match="destination must end"):
        write_review(ingest_text(source), tmp_path / "pack.yaml")
    assert sorted(tmp_path.iterdir()) == [destination, source]


def test_concurrent_review_writers_cannot_replace_existing_output(tmp_path):
    source = tmp_path / "manual.txt"
    source.write_text("A line", encoding="utf-8")
    review = ingest_text(source)
    destination = tmp_path / "manual.review.json"
    with ThreadPoolExecutor(max_workers=2) as pool:
        writes = [pool.submit(write_review, review, destination) for _ in range(2)]
    assert sum(write.exception() is None for write in writes) == 1
    assert sum(isinstance(write.exception(), FileExistsError) for write in writes) == 1
    assert json.loads(destination.read_text(encoding="utf-8"))["sha256"] == review.sha256
    assert sorted(tmp_path.iterdir()) == [destination, source]


def test_rejects_bad_input_or_unbounded_extraction(tmp_path):
    source = tmp_path / "manual.txt"
    source.write_bytes(b"\xff")
    with pytest.raises(UnicodeError):
        ingest_text(source)
    source.write_bytes(b"long")
    with pytest.raises(ValueError, match="exceeds 3 bytes"):
        ingest_text(source, max_bytes=3)

    class OverproducingExtractor:
        name = "test/v1"

        def extract(self, payload):
            yield EvidenceSpan("more than four", page=1)

    with pytest.raises(ValueError, match="produced too much text"):
        ingest_text(source, max_bytes=4, adapter=OverproducingExtractor())


def test_empty_or_whitespace_document_has_no_evidence(tmp_path):
    source = tmp_path / "empty.txt"
    source.write_text("\n \t\r\n", encoding="utf-8")
    assert ingest_text(source).spans == ()


def png_header(width=640, height=480):
    return b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + struct.pack(">II", width, height) + b"\0" * 9


def test_tesseract_uses_local_png_payload_and_retains_word_locations(tmp_path, monkeypatch):
    def run(argv, *, input, stdout, stderr, check, timeout, env):
        assert argv[:3] == ["tesseract", "stdin", "stdout"]
        assert argv[-2:] == ["--tessdata-dir", "/opt/ocr-data"]
        assert input == png_header() and check and timeout == 10
        assert stderr == subprocess.DEVNULL and env["OMP_THREAD_LIMIT"] == "1"
        stdout.write(b"level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\t"
                     b"left\ttop\twidth\theight\tconf\ttext\n"
                     b"4\t1\t1\t1\t1\t0\t10\t20\t50\t30\t-1\t\n"
                     b"5\t1\t1\t1\t1\t1\t10\t20\t50\t30\t92.1\tStatus\n")

    monkeypatch.setattr(subprocess, "run", run)
    source = tmp_path / "manual.png"
    source.write_bytes(png_header())
    review = ingest_text(source, adapter=TesseractExtractor(tessdata_dir="/opt/ocr-data"))

    assert review.extractor == "tesseract-eng-tsv/v1"
    assert review.spans == (EvidenceSpan("Status", page=1, bbox=(10, 20, 60, 50)),)


def test_tesseract_limits_bytes_and_pixels_before_launch(monkeypatch):
    def run(*args, **kwargs):
        pytest.fail("unsupported input launched OCR")

    monkeypatch.setattr(subprocess, "run", run)
    adapter = TesseractExtractor()
    with pytest.raises(ValueError, match="PNG image"):
        tuple(adapter.extract(b"%PDF-1.6"))
    with pytest.raises(ValueError, match="pixel limit"):
        tuple(adapter.extract(png_header(40_000, 40_000)))
    monkeypatch.setattr("czengine.ingest.MAX_SOURCE_BYTES", 32)
    with pytest.raises(ValueError, match="byte or pixel limit"):
        tuple(adapter.extract(png_header()))


def test_tesseract_fails_closed_on_timeout(monkeypatch):
    def run(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, 0.1)

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(ValueError, match="timed out"):
        tuple(TesseractExtractor(timeout=0.1).extract(png_header()))
