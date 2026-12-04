import hashlib
import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from czengine.ingest import EvidenceSpan, ingest_text, write_review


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
