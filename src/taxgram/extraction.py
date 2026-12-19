"""Page-preserving text extraction for official IRS PDF source documents."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from io import BytesIO
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pypdf import PdfReader


ExtractionStatus = Literal["text_extracted", "partial_ocr_required", "needs_ocr"]


@dataclass(frozen=True, slots=True)
class ExtractedPage:
    page_number: int
    text: str
    character_count: int
    has_text: bool


@dataclass(frozen=True, slots=True)
class PDFExtraction:
    source_id: str
    source_sha256: str
    extractor_version: str
    extracted_at: datetime
    status: ExtractionStatus
    page_count: int
    text_character_count: int
    pages: tuple[ExtractedPage, ...]


@dataclass(frozen=True, slots=True)
class StoredExtraction:
    source_id: str
    source_sha256: str
    extraction_sha256: str
    storage_key: str
    size_bytes: int
    stored_at: datetime


class PDFTextExtractor:
    """Extract searchable text page-by-page; scanned pages are explicitly flagged."""

    VERSION = "pypdf-layout-v1"

    def __init__(self, max_pages: int = 1000) -> None:
        if max_pages <= 0:
            raise ValueError("max_pages must be positive")
        self.max_pages = max_pages

    def extract(self, content: bytes, source_id: str, source_sha256: str) -> PDFExtraction:
        if not content.startswith(b"%PDF-"):
            raise ValueError("source bytes are not a PDF")
        actual_sha = hashlib.sha256(content).hexdigest()
        if actual_sha != source_sha256.lower():
            raise ValueError("PDF bytes do not match the registered source SHA-256")
        reader = PdfReader(BytesIO(content), strict=False)
        if reader.is_encrypted:
            raise ValueError("encrypted IRS source PDFs are not supported for extraction")
        if len(reader.pages) == 0:
            raise ValueError("PDF contains no pages")
        if len(reader.pages) > self.max_pages:
            raise ValueError("PDF page count exceeds configured extraction limit")
        pages: list[ExtractedPage] = []
        for index, page in enumerate(reader.pages, start=1):
            text = (page.extract_text(extraction_mode="layout") or "").replace("\x00", "").strip()
            pages.append(ExtractedPage(index, text, len(text), bool(text)))
        populated = sum(page.has_text for page in pages)
        if populated == len(pages):
            status: ExtractionStatus = "text_extracted"
        elif populated == 0:
            status = "needs_ocr"
        else:
            status = "partial_ocr_required"
        return PDFExtraction(
            source_id=source_id,
            source_sha256=actual_sha,
            extractor_version=self.VERSION,
            extracted_at=datetime.now(UTC),
            status=status,
            page_count=len(pages),
            text_character_count=sum(page.character_count for page in pages),
            pages=tuple(pages),
        )


class FilesystemExtractionStore:
    """Content-addressed JSON sidecars containing page-level extracted text."""

    def __init__(self, root: str | Path, max_bytes: int = 50 * 1024 * 1024) -> None:
        self.root = Path(root).expanduser().resolve()
        self.max_bytes = max_bytes
        if max_bytes <= 0:
            raise ValueError("max_bytes must be positive")
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)

    def store(self, extraction: PDFExtraction) -> StoredExtraction:
        payload = json.dumps(
            {
                "source_id": extraction.source_id,
                "source_sha256": extraction.source_sha256,
                "extractor_version": extraction.extractor_version,
                "extracted_at": extraction.extracted_at.isoformat(),
                "status": extraction.status,
                "page_count": extraction.page_count,
                "text_character_count": extraction.text_character_count,
                "pages": [asdict(page) for page in extraction.pages],
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        if len(payload) > self.max_bytes:
            raise ValueError("extracted text artifact exceeds configured size limit")
        digest = hashlib.sha256(payload).hexdigest()
        relative = Path(digest[:2]) / f"{digest}.json"
        destination = self.root / relative
        parent = destination.parent
        parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not parent.resolve().is_relative_to(self.root):
            raise ValueError("extraction storage path escaped configured root")
        if destination.exists():
            existing = destination.read_bytes()
            if hashlib.sha256(existing).hexdigest() != digest:
                raise ValueError("existing extraction artifact failed integrity check")
        else:
            fd, temporary = tempfile.mkstemp(prefix=".taxgram-extract-", dir=parent)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(payload)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.chmod(temporary, 0o600)
                os.replace(temporary, destination)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
        return StoredExtraction(
            source_id=extraction.source_id,
            source_sha256=extraction.source_sha256,
            extraction_sha256=digest,
            storage_key=relative.as_posix(),
            size_bytes=len(payload),
            stored_at=datetime.now(UTC),
        )
