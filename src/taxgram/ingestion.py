"""Batch retrieval and page-level extraction for registered IRS source candidates."""
from __future__ import annotations

from dataclasses import dataclass

from .extraction import FilesystemExtractionStore, PDFTextExtractor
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
    extraction_status: str | None = None
    extraction_sha256: str | None = None
    extraction_storage_key: str | None = None
    page_count: int | None = None
    text_character_count: int | None = None
    extraction_error: str | None = None
    error: str | None = None


class IRSBatchIngestion:
    """Retrieve and extract IRS PDFs without approving source authority."""

    def __init__(
        self,
        repository: SQLAlchemySourceRepository,
        fetcher: OfficialSourceFetcher,
        extractor: PDFTextExtractor | None = None,
        extraction_store: FilesystemExtractionStore | None = None,
    ) -> None:
        if (extractor is None) != (extraction_store is None):
            raise ValueError("extractor and extraction_store must be configured together")
        self.repository = repository
        self.fetcher = fetcher
        self.extractor = extractor
        self.extraction_store = extraction_store

    def retrieve(self, sources: tuple[SourceRecord, ...]) -> tuple[SourceIngestionResult, ...]:
        results: list[SourceIngestionResult] = []
        for source in sources:
            try:
                self.repository.ensure_registered(source)
                artifact: StoredSourceDocument = self.fetcher.fetch(source)
                self.repository.record_retrieval(
                    source.source_id, artifact.stored_at, artifact.sha256, extraction_status="retrieved"
                )
            except Exception as exc:
                results.append(SourceIngestionResult(source_id=source.source_id, status="failed", error=str(exc)))
                continue

            extraction_status = None
            extraction_sha256 = None
            extraction_storage_key = None
            page_count = None
            text_character_count = None
            extraction_error = None
            if self.extractor is not None and self.extraction_store is not None:
                try:
                    pdf_bytes = self.fetcher.store.read_pdf(artifact.storage_key)
                    extraction = self.extractor.extract(pdf_bytes, source.source_id, artifact.sha256)
                    stored_extraction = self.extraction_store.store(extraction)
                    self.repository.record_extraction(
                        source_id=source.source_id,
                        source_sha256=artifact.sha256,
                        extraction_sha256=stored_extraction.extraction_sha256,
                        storage_key=stored_extraction.storage_key,
                        page_count=extraction.page_count,
                        text_character_count=extraction.text_character_count,
                        status=extraction.status,
                        extractor_version=extraction.extractor_version,
                        extracted_at=extraction.extracted_at,
                    )
                    extraction_status = extraction.status
                    extraction_sha256 = stored_extraction.extraction_sha256
                    extraction_storage_key = stored_extraction.storage_key
                    page_count = extraction.page_count
                    text_character_count = extraction.text_character_count
                except Exception as exc:
                    extraction_status = "failed"
                    extraction_error = str(exc)

            results.append(SourceIngestionResult(
                source_id=source.source_id,
                status="retrieved",
                sha256=artifact.sha256,
                storage_key=artifact.storage_key,
                size_bytes=artifact.size_bytes,
                extraction_status=extraction_status,
                extraction_sha256=extraction_sha256,
                extraction_storage_key=extraction_storage_key,
                page_count=page_count,
                text_character_count=text_character_count,
                extraction_error=extraction_error,
            ))
        return tuple(results)
