"""Content-addressed storage for retrieved official source PDFs."""
from __future__ import annotations

import hashlib
import os
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse

from .models import SourceRecord


OFFICIAL_HOSTS = frozenset({
    "irs.gov", "www.irs.gov", "uscode.house.gov", "www.govinfo.gov", "govinfo.gov",
    "ecfr.gov", "www.ecfr.gov", "supremecourt.gov", "www.supremecourt.gov",
})


@dataclass(frozen=True, slots=True)
class StoredSourceDocument:
    source_id: str
    sha256: str
    size_bytes: int
    storage_key: str
    mime_type: str
    stored_at: datetime


class FilesystemSourceDocumentStore:
    """Stores official-source PDF bytes by SHA-256; never stores taxpayer evidence here."""

    def __init__(self, root: str | Path, max_bytes: int = 25 * 1024 * 1024) -> None:
        self.root = Path(root).expanduser().resolve()
        self.max_bytes = max_bytes
        if max_bytes <= 0:
            raise ValueError("max_bytes must be positive")
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)

    def store_pdf(self, source: SourceRecord, content: bytes) -> StoredSourceDocument:
        host = (urlparse(source.uri).hostname or "").lower()
        if host not in OFFICIAL_HOSTS:
            raise ValueError("source host is not on the official authority allowlist")
        if not isinstance(content, bytes) or not content.startswith(b"%PDF-"):
            raise ValueError("source document must contain PDF bytes")
        if len(content) > self.max_bytes:
            raise ValueError("source PDF exceeds configured size limit")
        digest = hashlib.sha256(content).hexdigest()
        if source.content_sha256 and source.content_sha256.lower() != digest:
            raise ValueError("downloaded source content does not match registered SHA-256")
        relative = Path(digest[:2]) / f"{digest}.pdf"
        destination = self.root / relative
        parent = destination.parent
        parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not parent.resolve().is_relative_to(self.root):
            raise ValueError("storage path escaped configured root")
        if destination.exists():
            if hashlib.sha256(destination.read_bytes()).hexdigest() != digest:
                raise ValueError("existing content-addressed object failed integrity check")
        else:
            fd, temporary = tempfile.mkstemp(prefix=".taxgram-", dir=parent)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(content)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.chmod(temporary, 0o600)
                os.replace(temporary, destination)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
        return StoredSourceDocument(source.source_id, digest, len(content), relative.as_posix(),
                                    "application/pdf", datetime.now(UTC))

    def read_pdf(self, storage_key: str) -> bytes:
        """Read a stored PDF by key while enforcing the configured storage boundary."""
        candidate = (self.root / storage_key).resolve()
        if not candidate.is_relative_to(self.root) or candidate.suffix.lower() != ".pdf":
            raise ValueError("source storage key is outside the PDF store")
        content = candidate.read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        if not content.startswith(b"%PDF-") or candidate.stem != digest:
            raise ValueError("stored source PDF failed content-address integrity validation")
        if len(content) > self.max_bytes:
            raise ValueError("stored source PDF exceeds configured size limit")
        return content
