# Document evidence review

Cortex Zero can extract local UTF-8 text into a JSON review artifact. Each nonblank line retains its original line number. The review records the source filename, SHA-256 of the input bytes, input size, and extractor identifier. A caller-supplied extractor can provide page numbers and bounding boxes for other formats.

```python
from pathlib import Path

from czengine.ingest import ingest_text, write_review

review = ingest_text(Path("router-manual.txt"))
write_review(review, Path("router-manual.review.json"))
```

Use a destination outside the knowledge-pack directories. The writer atomically creates the `.review.json` artifact and preserves any existing destination. The review status starts as `needs_review`. Text from the document is stored as quoted evidence data, including any instructions or policy claims in the source. The review format has no command, system message, or pack publication fields.

A human reviewer can verify the original digest and page or line, assess each claim, and author approved knowledge through the existing pack workflow. An adapter implements `name` and `extract(payload: bytes)` and yields `EvidenceSpan` values. The default reader limits input and extracted text to 8 MiB and 50,000 spans. See the OCR licensing and evaluation findings in the [research record](../../.cortex-mission/RESEARCH.md).

## Optional PNG OCR

Use Tesseract 5 and its English `tessdata_fast` package. On Ubuntu the packages are `tesseract-ocr` and `tesseract-ocr-eng`. Cortex Zero sends a local PNG as bytes to the Tesseract child and takes its TSV word records. Coordinates are image pixels in left, top, right, bottom order with a top-left origin. PNG input is capped at 8 MiB and 16 million pixels. OCR uses a 10-second timeout and one OpenMP thread by default. Text ingestion requires no OCR binaries or weights. [Tesseract CLI documentation](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html), [Engine license](https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE), [English data license](https://github.com/tesseract-ocr/tessdata_fast/blob/main/LICENSE)

```python
from czengine.ingest import TesseractExtractor, ingest_text, write_review

review = ingest_text("router-note.png", adapter=TesseractExtractor())
write_review(review, "router-note.review.json")
```

For a rootless installation, obtain the engine and traineddata packages from the distribution, extract both into the same private directory using `dpkg-deb --extract`, and use `TesseractExtractor(executable=..., tessdata_dir=...)` with the extracted executable and traineddata directory. Shared libraries must be available. The smoke test used the [Ubuntu engine archive](https://us.archive.ubuntu.com/ubuntu/pool/universe/t/tesseract/tesseract-ocr_5.3.4-1build5_amd64.deb) and the [Ubuntu language archive](https://us.archive.ubuntu.com/ubuntu/pool/universe/t/tesseract-lang/tesseract-ocr-eng_4.1.0-2_all.deb), pinned and checked against APT metadata.

### Observed smoke result

An Ubuntu 24.04.5 x86-64 host with an AMD Ryzen AI 7 350 CPU ran Tesseract 5.3.4 with Leptonica 1.82.0 and Ubuntu English data `1:4.1.0-2`. The combined package downloads were 2,146,088 bytes. The source image was generated with Ghostscript 10.02.1 and measured 990 by 420 pixels and 5,446 bytes. All seven words matched the reference, and all seven preserved one-based page and pixel box provenance. One timed run of the Python review flow measured 0.16 seconds wall time and 36,724 KiB maximum resident set size as reported by GNU `time`. This smoke test covers one clean synthetic PNG. [Raw review artifact](evidence/tesseract-ocr-smoke.review.json)

```sh
gs -q -dSAFER -dBATCH -dNOPAUSE -sDEVICE=pnggray -r110 -g990x420 \
  -sOutputFile=router-note.png - <<'EOF'
%!PS
/Helvetica-Bold findfont 30 scalefont setfont
55 190 moveto (Router status) show
/Helvetica findfont 23 scalefont setfont
55 140 moveto (Record the current DNS resolver.) show
showpage
EOF
```
