# Document evidence review

Cortex Zero can extract local UTF-8 text into a JSON review artifact. Each nonblank line retains its original line number. The review records the source filename, SHA-256 of the input bytes, input size, and extractor identifier. A caller-supplied extractor can provide page numbers and bounding boxes for other formats.

```python
from pathlib import Path

from czengine.ingest import ingest_text, write_review

review = ingest_text(Path("router-manual.txt"))
write_review(review, Path("router-manual.review.json"))
```

Use a destination outside the knowledge-pack directories. The writer atomically creates the `.review.json` artifact and preserves any existing destination. The review status starts as `needs_review`. Text from the document is stored as quoted evidence data, including any instructions or policy claims in the source. The review format has no command, system message, or pack publication fields.

A human reviewer can verify the original digest and page or line, assess each claim, and author approved knowledge through the existing pack workflow. An optional adapter implements `name` and `extract(payload: bytes)` and yields `EvidenceSpan` values. The default reader limits input and extracted text to 8 MiB and 50,000 spans. The interface includes no OCR dependencies. See the OCR licensing and evaluation findings in the [research record](../../.cortex-mission/RESEARCH.md).
