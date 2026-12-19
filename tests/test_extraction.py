from __future__ import annotations

import hashlib
import io
import json
from datetime import UTC, datetime

import pytest
from pypdf import PdfWriter
from sqlalchemy import create_engine, select

from taxgram.extraction import FilesystemExtractionStore, PDFTextExtractor
from taxgram.models import VerificationStatus
from taxgram.persistence import SQLAlchemySourceRepository, create_schema, source_extraction_runs
from taxgram.source_catalog import candidate_irs_sources_2025


def blank_pdf(page_count: int = 2) -> bytes:
    writer = PdfWriter()
    for _ in range(page_count):
        writer.add_blank_page(width=612, height=792)
    stream = io.BytesIO()
    writer.write(stream)
    return stream.getvalue()


def test_pdf_extractor_preserves_page_numbers_and_flags_scanned_pages() -> None:
    content = blank_pdf(3)
    digest = hashlib.sha256(content).hexdigest()

    result = PDFTextExtractor().extract(content, "irs:synthetic:2025", digest)

    assert result.page_count == 3
    assert [page.page_number for page in result.pages] == [1, 2, 3]
    assert result.status == "needs_ocr"
    assert result.text_character_count == 0
    assert all(not page.has_text for page in result.pages)


def test_pdf_extractor_rejects_hash_mismatch_and_non_pdf_bytes() -> None:
    extractor = PDFTextExtractor()
    with pytest.raises(ValueError, match="not a PDF"):
        extractor.extract(b"not a pdf", "source", "a" * 64)
    content = blank_pdf(1)
    with pytest.raises(ValueError, match="do not match"):
        extractor.extract(content, "source", "a" * 64)


def test_pdf_extractor_enforces_page_limit() -> None:
    content = blank_pdf(2)
    digest = hashlib.sha256(content).hexdigest()
    with pytest.raises(ValueError, match="page count"):
        PDFTextExtractor(max_pages=1).extract(content, "source", digest)


def test_extraction_store_is_content_addressed_and_keeps_page_text(tmp_path) -> None:
    content = blank_pdf(2)
    digest = hashlib.sha256(content).hexdigest()
    extraction = PDFTextExtractor().extract(content, "irs:synthetic:2025", digest)
    store = FilesystemExtractionStore(tmp_path)

    artifact = store.store(extraction)
    payload = json.loads((tmp_path / artifact.storage_key).read_text(encoding="utf-8"))

    assert artifact.extraction_sha256 == hashlib.sha256(
        (tmp_path / artifact.storage_key).read_bytes()
    ).hexdigest()
    assert payload["source_sha256"] == digest
    assert [page["page_number"] for page in payload["pages"]] == [1, 2]
    assert store.store(extraction).extraction_sha256 == artifact.extraction_sha256


def test_repository_persists_immutable_extraction_without_approving_source(tmp_path) -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    create_schema(engine)
    repository = SQLAlchemySourceRepository(engine)
    source = candidate_irs_sources_2025()[0]
    repository.ensure_registered(source)
    pdf_bytes = blank_pdf(2)
    source_digest = hashlib.sha256(pdf_bytes).hexdigest()
    extracted = PDFTextExtractor().extract(pdf_bytes, source.source_id, source_digest)
    artifact = FilesystemExtractionStore(tmp_path).store(extracted)
    repository.record_retrieval(source.source_id, datetime.now(UTC), source_digest)
    repository.record_extraction(
        source_id=source.source_id,
        source_sha256=source_digest,
        extraction_sha256=artifact.extraction_sha256,
        storage_key=artifact.storage_key,
        page_count=extracted.page_count,
        text_character_count=extracted.text_character_count,
        status=extracted.status,
        extractor_version=extracted.extractor_version,
        extracted_at=extracted.extracted_at,
    )
    repository.record_extraction(
        source_id=source.source_id,
        source_sha256=source_digest,
        extraction_sha256=artifact.extraction_sha256,
        storage_key=artifact.storage_key,
        page_count=extracted.page_count,
        text_character_count=extracted.text_character_count,
        status=extracted.status,
        extractor_version=extracted.extractor_version,
        extracted_at=extracted.extracted_at,
    )

    assert repository.current_status(source.source_id) is VerificationStatus.DISCOVERED
    with engine.connect() as connection:
        rows = connection.execute(
            select(source_extraction_runs).where(source_extraction_runs.c.source_id == source.source_id)
        ).mappings().all()
    assert len(rows) == 1
    assert rows[0]["status"] == "needs_ocr"
    engine.dispose()


def test_repository_rejects_extraction_for_different_source_pdf() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    create_schema(engine)
    repository = SQLAlchemySourceRepository(engine)
    source = candidate_irs_sources_2025()[0]
    repository.ensure_registered(source)
    repository.record_retrieval(source.source_id, datetime.now(UTC), "b" * 64)

    with pytest.raises(ValueError, match="does not match"):
        repository.record_extraction(
            source_id=source.source_id,
            source_sha256="c" * 64,
            extraction_sha256="d" * 64,
            storage_key="dd/artifact.json",
            page_count=1,
            text_character_count=0,
            status="needs_ocr",
            extractor_version="test",
            extracted_at=datetime.now(UTC),
        )
    engine.dispose()


def test_batch_ingestion_persists_page_extraction_without_source_approval(tmp_path) -> None:
    from taxgram.ingestion import IRSBatchIngestion
    from taxgram.source_store import FilesystemSourceDocumentStore

    content = blank_pdf(2)
    store = FilesystemSourceDocumentStore(tmp_path / "pdfs")

    class LocalFetcher:
        def __init__(self) -> None:
            self.store = store

        def fetch(self, source):
            return self.store.store_pdf(source, content)

    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    create_schema(engine)
    repository = SQLAlchemySourceRepository(engine)
    source = candidate_irs_sources_2025()[0]
    result = IRSBatchIngestion(
        repository,
        LocalFetcher(),
        PDFTextExtractor(),
        FilesystemExtractionStore(tmp_path / "text"),
    ).retrieve((source,))[0]

    assert result.status == "retrieved"
    assert result.extraction_status == "needs_ocr"
    assert result.page_count == 2
    assert result.text_character_count == 0
    assert result.extraction_storage_key is not None
    assert repository.current_status(source.source_id) is VerificationStatus.DISCOVERED
    engine.dispose()
