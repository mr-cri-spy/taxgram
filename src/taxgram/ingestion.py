"""Batch retrieval orchestration for registered 2025 IRS source candidates."""
from __future__ import annotations

from dataclasses import dataclass

from .models import SourceRecord
from .persistence import SQLAlchemySourceRepository
from .source_fetch import OfficialSourceFetcher
from .source_store import StoredSourceDocument


@dataclass(frozen=True, slots=True)
class SourceIngestionResult:
    source_id: str
    status: str
    sha256: str | None = None
    storage_key: str | None = None
    size_bytes: int | None = None
    error: str | None = None


class IRSBatchIngestion:
    """Retrieve official candidate PDFs and persist hashes without approving authority."""

    def __init__(self, repository: SQLAlchemySourceRepository, fetcher: OfficialSourceFetcher) -> None:
        self.repository = repository
        self.fetcher = fetcher

    def retrieve(self, sources: tuple[SourceRecord, ...]) -> tuple[SourceIngestionResult, ...]:
        results: list[SourceIngestionResult] = []
        for source in sources:
            try:
                self.repository.ensure_registered(source)
                artifact: StoredSourceDocument = self.fetcher.fetch(source)
                self.repository.record_retrieval(
                    source.source_id, artifact.stored_at, artifact.sha256, extraction_status="retrieved"
                )
                results.append(SourceIngestionResult(
                    source_id=source.source_id, status="retrieved", sha256=artifact.sha256,
                    storage_key=artifact.storage_key, size_bytes=artifact.size_bytes,
                ))
            except Exception as exc:  # one unavailable document must not stop the remaining source set
                results.append(SourceIngestionResult(source_id=source.source_id, status="failed", error=str(exc)))
        return tuple(results)
