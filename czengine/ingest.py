"""Extract source-linked document evidence for human review."""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
import tempfile
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

MAX_SOURCE_BYTES = 8 * 1024 * 1024
MAX_SPANS = 50_000
REVIEW_SUFFIX = ".review.json"


@dataclass(frozen=True)
class EvidenceSpan:
    text: str
    line: int | None = None
    page: int | None = None
    bbox: tuple[float, float, float, float] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("evidence span needs text")
        if self.line is None and self.page is None:
            raise ValueError("evidence span needs a line or page number")
        for number in (self.line, self.page):
            if number is not None and (type(number) is not int or number < 1):
                raise ValueError("line and page numbers must be positive integers")
        if self.bbox is not None:
            if self.page is None or len(self.bbox) != 4 or not all(map(math.isfinite, self.bbox)):
                raise ValueError("a bounding box needs a page and four finite coordinates")
            left, top, right, bottom = self.bbox
            if left > right or top > bottom:
                raise ValueError("a bounding box must go from upper left to lower right")


class DocumentExtractor(Protocol):
    """A caller-selected local adapter identified by a name and version."""

    name: str

    def extract(self, payload: bytes) -> Iterable[EvidenceSpan]: ...


@dataclass(frozen=True)
class DocumentReview:
    source: str
    sha256: str
    size_bytes: int
    extractor: str
    spans: tuple[EvidenceSpan, ...]


def _utf8_spans(payload: bytes) -> Iterable[EvidenceSpan]:
    with io.StringIO(payload.decode("utf-8-sig"), newline=None) as source:
        for line, text in enumerate(source, start=1):
            if text.strip():
                yield EvidenceSpan(text.removesuffix("\n"), line=line)


def ingest_text(source: str | Path, *, adapter: DocumentExtractor | None = None,
                max_bytes: int = MAX_SOURCE_BYTES) -> DocumentReview:
    """Hash the source bytes and extract bounded evidence with line or page provenance."""
    path = Path(source).expanduser()
    if max_bytes < 1:
        raise ValueError("max_bytes must be positive")
    if not path.is_file():
        raise ValueError(f"document source must be a regular file: {path}")
    with path.open("rb") as source_file:
        payload = source_file.read(max_bytes + 1)
    if len(payload) > max_bytes:
        raise ValueError(f"document source exceeds {max_bytes} bytes")

    extracted = adapter.extract(payload) if adapter is not None else _utf8_spans(payload)
    spans = []
    text_bytes = 0
    for span in extracted:
        if not isinstance(span, EvidenceSpan):
            raise ValueError("document extractor must yield EvidenceSpan values")
        text_bytes += len(span.text.encode("utf-8"))
        if len(spans) >= MAX_SPANS or text_bytes > max_bytes:
            raise ValueError("document extraction produced too much text")
        spans.append(span)
    return DocumentReview(path.name, hashlib.sha256(payload).hexdigest(), len(payload),
                          adapter.name if adapter is not None else "utf8-lines/v1", tuple(spans))


def write_review(review: DocumentReview, destination: str | Path) -> Path:
    """Atomically create a JSON review artifact without overwriting an existing file."""
    path = Path(destination).expanduser()
    if not path.name.endswith(REVIEW_SUFFIX):
        raise ValueError(f"document review destination must end in {REVIEW_SUFFIX}")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         prefix=".cz-review-", delete=False) as stream:
            temporary = Path(stream.name)
            record = {"format": "cortexzero.document-review.v1", "status": "needs_review", **asdict(review)}
            json.dump(record, stream, indent=2, allow_nan=False)
            stream.write("\n")
        os.link(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return path
