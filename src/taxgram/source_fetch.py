"""Bounded HTTPS retrieval for official tax source PDFs."""
from __future__ import annotations

from urllib.parse import urljoin, urlparse

import httpx

from .models import SourceRecord
from .source_store import OFFICIAL_HOSTS, FilesystemSourceDocumentStore, StoredSourceDocument


class OfficialSourceFetcher:
    """Fetch official PDF sources with host-checked redirects and strict size limits."""

    def __init__(
        self,
        store: FilesystemSourceDocumentStore,
        *,
        timeout_seconds: float = 20.0,
        max_bytes: int = 25 * 1024 * 1024,
        transport: httpx.BaseTransport | None = None,
        max_redirects: int = 3,
    ) -> None:
        if timeout_seconds <= 0 or max_bytes <= 0 or max_redirects < 0:
            raise ValueError("timeout, max_bytes and redirect limits must be positive")
        self.store = store
        self.timeout_seconds = timeout_seconds
        self.max_bytes = max_bytes
        self.transport = transport
        self.max_redirects = max_redirects

    def fetch(self, source: SourceRecord) -> StoredSourceDocument:
        url = source.uri
        with httpx.Client(timeout=self.timeout_seconds, follow_redirects=False, transport=self.transport) as client:
            for redirect_count in range(self.max_redirects + 1):
                self._validate_url(url)
                with client.stream("GET", url, headers={"Accept": "application/pdf"}) as response:
                    if response.status_code in {301, 302, 303, 307, 308}:
                        location = response.headers.get("location")
                        if not location or redirect_count >= self.max_redirects:
                            raise ValueError("official source redirect is missing or exceeds limit")
                        url = urljoin(url, location)
                        continue
                    response.raise_for_status()
                    content_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
                    if content_type not in {"application/pdf", "application/octet-stream"}:
                        raise ValueError("official source response is not a PDF content type")
                    chunks: list[bytes] = []
                    total = 0
                    for chunk in response.iter_bytes():
                        total += len(chunk)
                        if total > self.max_bytes:
                            raise ValueError("official source PDF exceeds configured size limit")
                        chunks.append(chunk)
                    content = b"".join(chunks)
                    if not content.startswith(b"%PDF-"):
                        raise ValueError("official source response does not contain PDF bytes")
                    return self.store.store_pdf(source, content)
        raise ValueError("official source retrieval did not produce a document")

    @staticmethod
    def _validate_url(url: str) -> None:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or host not in OFFICIAL_HOSTS or parsed.username or parsed.password:
            raise ValueError("source URL or redirect is outside the official HTTPS allowlist")
