from datetime import UTC, datetime

from sqlalchemy import create_engine

from taxgram.ingestion import IRSBatchIngestion
from taxgram.models import SourceRecord, VerificationStatus
from taxgram.persistence import SQLAlchemySourceRepository, create_schema
from taxgram.source_catalog import candidate_irs_sources_2025
from taxgram.source_store import StoredSourceDocument


class FakeFetcher:
    def __init__(self, fail_source_id: str | None = None) -> None:
        self.fail_source_id = fail_source_id

    def fetch(self, source: SourceRecord) -> StoredSourceDocument:
        if source.source_id == self.fail_source_id:
            raise OSError("synthetic retrieval failure")
        return StoredSourceDocument(
            source_id=source.source_id,
            sha256="c" * 64,
            size_bytes=128,
            storage_key=f"cc/{'c' * 64}.pdf",
            mime_type="application/pdf",
            stored_at=datetime(2026, 12, 19, tzinfo=UTC),
        )


def test_batch_ingestion_persists_retrieval_without_approving_sources() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    create_schema(engine)
    repository = SQLAlchemySourceRepository(engine)
    sources = candidate_irs_sources_2025()[:2]

    results = IRSBatchIngestion(repository, FakeFetcher()).retrieve(sources)

    assert [result.status for result in results] == ["retrieved", "retrieved"]
    assert all(result.sha256 == "c" * 64 for result in results)
    for source in sources:
        assert repository.current_status(source.source_id) is VerificationStatus.DISCOVERED
    engine.dispose()


def test_batch_ingestion_continues_after_single_source_failure() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    create_schema(engine)
    repository = SQLAlchemySourceRepository(engine)
    sources = candidate_irs_sources_2025()[:3]

    results = IRSBatchIngestion(repository, FakeFetcher(sources[1].source_id)).retrieve(sources)

    assert [result.status for result in results] == ["retrieved", "failed", "retrieved"]
    assert results[1].error == "synthetic retrieval failure"
    engine.dispose()
