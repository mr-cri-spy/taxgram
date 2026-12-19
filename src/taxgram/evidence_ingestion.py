"""Orchestrate taxpayer PDF storage and durable evidence registration."""
from __future__ import annotations

from dataclasses import dataclass

from .evidence import EvidenceDocument, EvidencePage, FilesystemEvidenceVault
from .evidence_persistence import SQLAlchemyEvidenceRepository


@dataclass(frozen=True, slots=True)
class EvidenceIngestionResult:
    document: EvidenceDocument
    page_count: int
    extracted_text_pages: int


class TaxpayerEvidenceIngestion:
    """Store a taxpayer PDF and persist its immutable metadata and page text."""

    def __init__(
        self, vault: FilesystemEvidenceVault, repository: SQLAlchemyEvidenceRepository
    ) -> None:
        self.vault = vault
        self.repository = repository

    def ingest_pdf(
        self,
        tenant_id: str,
        taxpayer_id: str,
        tax_year: int,
        document_type: str,
        filename: str,
        content: bytes,
    ) -> EvidenceIngestionResult:
        document, pages = self.vault.store_pdf(
            tenant_id, taxpayer_id, tax_year, document_type, filename, content
        )
        self.repository.register_document(document, pages)
        return EvidenceIngestionResult(
            document=document,
            page_count=len(pages),
            extracted_text_pages=sum(bool(page.text) for page in pages),
        )
