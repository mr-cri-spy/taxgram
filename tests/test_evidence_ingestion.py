from datetime import UTC, datetime
import io

from pypdf import PdfWriter
from sqlalchemy import create_engine

from taxgram.evidence import FilesystemEvidenceVault
from taxgram.evidence_ingestion import TaxpayerEvidenceIngestion
from taxgram.evidence_persistence import SQLAlchemyEvidenceRepository
from taxgram.persistence import create_schema


def _blank_pdf() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    stream = io.BytesIO()
    writer.write(stream)
    return stream.getvalue()


def test_ingestion_service_stores_and_persists_taxpayer_pdf(tmp_path) -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    create_schema(engine)
    repository = SQLAlchemyEvidenceRepository(engine)
    service = TaxpayerEvidenceIngestion(FilesystemEvidenceVault(tmp_path), repository)

    result = service.ingest_pdf(
        "tenant-a", "taxpayer-1", 2025, "W2", "../../w2.pdf", _blank_pdf()
    )

    assert result.page_count == 1
    assert result.extracted_text_pages == 0
    assert result.document.status.value == "needs_ocr"
    assert repository.candidates_for_taxpayer("tenant-a", "taxpayer-1", 2025) == ()
    engine.dispose()
