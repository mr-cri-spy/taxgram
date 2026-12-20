"""SQLAlchemy persistence for append-only IRS source metadata and review history."""
from __future__ import annotations
from datetime import date
from typing import Any
from sqlalchemy import JSON, Date, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, MetaData, String, Table, Column, Text, create_engine, insert, select, update
from sqlalchemy.engine import Engine
from .models import SourceRecord, VerificationStatus
from .sources import SourceReviewEvent, _ALLOWED_TRANSITIONS

metadata = MetaData()
source_records = Table(
    "taxgram_source_records", metadata,
    Column("source_id", String(200), primary_key=True),
    Column("title", String(500), nullable=False),
    Column("uri", String(2048), nullable=False),
    Column("category", String(80), nullable=False),
    Column("tax_years", JSON, nullable=False),
    Column("publication_date", Date, nullable=True),
    Column("revision_date", Date, nullable=True),
    Column("retrieved_at", DateTime(timezone=True), nullable=True),
    Column("content_sha256", String(64), nullable=True),
    Column("extraction_status", String(80), nullable=False),
    Column("verification_status", String(40), nullable=False),
    Column("superseded_by", String(200), nullable=True),
)
source_review_events = Table(
    "taxgram_source_review_events", metadata,
    Column("sequence", Integer, primary_key=True, autoincrement=True),
    Column("event_id", String(200), nullable=False, unique=True),
    Column("source_id", String(200), ForeignKey("taxgram_source_records.source_id", ondelete="RESTRICT"), nullable=False),
    Column("status", String(40), nullable=False),
    Column("reviewer", String(200), nullable=False),
    Column("rationale", String(4000), nullable=False),
    Column("recorded_at", DateTime(timezone=True), nullable=False),
)
Index("ix_taxgram_source_review_source_time", source_review_events.c.source_id, source_review_events.c.sequence)

source_extraction_runs = Table(
    "taxgram_source_extraction_runs", metadata,
    Column("extraction_id", String(64), primary_key=True),
    Column("source_id", String(200), ForeignKey("taxgram_source_records.source_id", ondelete="RESTRICT"), nullable=False),
    Column("source_sha256", String(64), nullable=False),
    Column("extraction_sha256", String(64), nullable=False),
    Column("storage_key", String(1024), nullable=False),
    Column("page_count", Integer, nullable=False),
    Column("text_character_count", Integer, nullable=False),
    Column("status", String(40), nullable=False),
    Column("extractor_version", String(100), nullable=False),
    Column("extracted_at", DateTime(timezone=True), nullable=False),
)
Index("ix_taxgram_source_extraction_source_time", source_extraction_runs.c.source_id, source_extraction_runs.c.extracted_at)

calculation_rules = Table(
    "taxgram_calculation_rules", metadata,
    Column("rule_id", String(200), primary_key=True),
    Column("version", String(80), primary_key=True),
    Column("output_node_id", String(256), nullable=False),
    Column("tax_year", Integer, nullable=False),
    Column("spec_json", JSON, nullable=False),
    Column("source_ids", JSON, nullable=False),
    Column("authority_uris", JSON, nullable=False),
    Column("valid_from", Date, nullable=True),
    Column("valid_to", Date, nullable=True),
    Column("registered_at", DateTime(timezone=True), nullable=False),
)
Index("ix_taxgram_calculation_rule_output_year", calculation_rules.c.output_node_id,
      calculation_rules.c.tax_year)

calculation_rule_review_events = Table(
    "taxgram_calculation_rule_review_events", metadata,
    Column("sequence", Integer, primary_key=True, autoincrement=True),
    Column("event_id", String(64), nullable=False, unique=True),
    Column("rule_id", String(200), nullable=False),
    Column("version", String(80), nullable=False),
    Column("decision", String(20), nullable=False),
    Column("reviewer", String(200), nullable=False),
    Column("rationale", String(4000), nullable=False),
    Column("recorded_at", DateTime(timezone=True), nullable=False),
    ForeignKeyConstraint(
        ["rule_id", "version"],
        ["taxgram_calculation_rules.rule_id", "taxgram_calculation_rules.version"],
        ondelete="RESTRICT",
    ),
)
Index("ix_taxgram_calculation_rule_review_time",
      calculation_rule_review_events.c.rule_id,
      calculation_rule_review_events.c.version,
      calculation_rule_review_events.c.sequence)


def create_engine_from_url(database_url: str) -> Engine:
    if not database_url.strip():
        raise ValueError("DATABASE_URL must not be blank")
    return create_engine(database_url, pool_pre_ping=True, future=True)


def create_schema(engine: Engine) -> None:
    """Create the initial schema for tests and local bootstrap; production uses Alembic."""
    metadata.create_all(engine)


class SQLAlchemySourceRepository:
    """Transactional repository preserving source records and review events as append-only rows."""
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def register(self, source: SourceRecord) -> None:
        if source.verification_status is not VerificationStatus.DISCOVERED:
            raise ValueError("new sources must enter the repository as discovered")
        with self.engine.begin() as connection:
            connection.execute(insert(source_records).values(**self._source_values(source)))

    def ensure_registered(self, source: SourceRecord) -> None:
        """Register a discovered candidate once; reject identity drift on repeat runs."""
        if source.verification_status is not VerificationStatus.DISCOVERED:
            raise ValueError("new sources must enter the repository as discovered")
        with self.engine.begin() as connection:
            row = connection.execute(
                select(source_records).where(source_records.c.source_id == source.source_id).with_for_update()
            ).mappings().one_or_none()
            if row is None:
                connection.execute(insert(source_records).values(**self._source_values(source)))
                return
            if row["title"] != source.title or row["uri"] != source.uri or row["category"] != source.category or tuple(row["tax_years"]) != source.tax_years:
                raise ValueError(f"registered source identity changed: {source.source_id}")

    def record_retrieval(
        self, source_id: str, retrieved_at: Any, content_sha256: str, extraction_status: str = "retrieved"
    ) -> None:
        """Persist retrieval metadata without advancing legal/source approval status."""
        from datetime import datetime
        import re

        if not isinstance(retrieved_at, datetime) or retrieved_at.tzinfo is None or retrieved_at.utcoffset() is None:
            raise ValueError("retrieved_at must be a timezone-aware datetime")
        if not re.fullmatch(r"[a-fA-F0-9]{64}", content_sha256):
            raise ValueError("content_sha256 must be a SHA-256 hex digest")
        if not extraction_status.strip():
            raise ValueError("extraction_status must not be blank")
        with self.engine.begin() as connection:
            row = connection.execute(
                select(source_records.c.content_sha256, source_records.c.retrieved_at)
                .where(source_records.c.source_id == source_id).with_for_update()
            ).one_or_none()
            if row is None:
                raise KeyError(f"unknown source: {source_id}")
            if row.content_sha256 and row.content_sha256.lower() != content_sha256.lower():
                raise ValueError("retrieved content differs from the registered artifact; create a new source version")
            if row.content_sha256 is None:
                connection.execute(
                    update(source_records).where(source_records.c.source_id == source_id).values(
                        retrieved_at=retrieved_at, content_sha256=content_sha256,
                        extraction_status=extraction_status,
                    )
                )


    def record_extraction(
        self, source_id: str, source_sha256: str, extraction_sha256: str, storage_key: str,
        page_count: int, text_character_count: int, status: str, extractor_version: str,
        extracted_at: Any,
    ) -> None:
        """Persist an immutable page-level extraction artifact and update its current status."""
        import hashlib
        import re
        from datetime import datetime

        for digest in (source_sha256, extraction_sha256):
            if not re.fullmatch(r"[a-fA-F0-9]{64}", digest):
                raise ValueError("source and extraction digests must be SHA-256 hex values")
        if page_count <= 0 or text_character_count < 0:
            raise ValueError("page_count must be positive and text_character_count non-negative")
        if status not in {"text_extracted", "partial_ocr_required", "needs_ocr"}:
            raise ValueError("unsupported extraction status")
        if not storage_key.strip() or not extractor_version.strip():
            raise ValueError("storage_key and extractor_version must not be blank")
        if not isinstance(extracted_at, datetime) or extracted_at.tzinfo is None or extracted_at.utcoffset() is None:
            raise ValueError("extracted_at must be a timezone-aware datetime")
        extraction_id = hashlib.sha256(
            f"{source_id}:{source_sha256.lower()}:{extraction_sha256.lower()}".encode("utf-8")
        ).hexdigest()
        with self.engine.begin() as connection:
            source = connection.execute(
                select(source_records.c.content_sha256).where(source_records.c.source_id == source_id).with_for_update()
            ).scalar_one_or_none()
            if source is None:
                raise KeyError(f"unknown source: {source_id}")
            if not source or source.lower() != source_sha256.lower():
                raise ValueError("extraction source hash does not match the retrieved IRS PDF")
            existing = connection.execute(
                select(source_extraction_runs).where(source_extraction_runs.c.extraction_id == extraction_id)
            ).mappings().one_or_none()
            values = {
                "extraction_id": extraction_id, "source_id": source_id,
                "source_sha256": source_sha256.lower(), "extraction_sha256": extraction_sha256.lower(),
                "storage_key": storage_key, "page_count": page_count,
                "text_character_count": text_character_count, "status": status,
                "extractor_version": extractor_version, "extracted_at": extracted_at,
            }
            if existing is None:
                connection.execute(insert(source_extraction_runs).values(**values))
            elif any(existing[key] != value for key, value in values.items() if key != "extracted_at"):
                raise ValueError("extraction artifact metadata conflicts with an existing immutable record")
            connection.execute(
                update(source_records).where(source_records.c.source_id == source_id).values(extraction_status=status)
            )

    def record_review(self, event: SourceReviewEvent) -> None:
        with self.engine.begin() as connection:
            row = connection.execute(
                select(source_records).where(source_records.c.source_id == event.source_id).with_for_update()
            ).mappings().one_or_none()
            if row is None:
                raise KeyError(f"unknown source: {event.source_id}")
            latest = connection.execute(
                select(source_review_events.c.status, source_review_events.c.recorded_at, source_review_events.c.sequence)
                .where(source_review_events.c.source_id == event.source_id)
                .order_by(source_review_events.c.sequence.desc()).limit(1)
            ).one_or_none()
            current = VerificationStatus(latest.status if latest else row["verification_status"])
            if event.status not in _ALLOWED_TRANSITIONS[current]:
                raise ValueError(f"invalid source status transition: {current.value} -> {event.status.value}")
            if event.status is VerificationStatus.SOURCE_VERIFIED and not (row["content_sha256"] and row["retrieved_at"]):
                raise ValueError("source verification requires retrieval timestamp and content SHA-256")
            if latest:
                prior_time = latest.recorded_at
                if prior_time.tzinfo is None:
                    prior_time = prior_time.replace(tzinfo=event.recorded_at.tzinfo)
                if event.recorded_at < prior_time:
                    raise ValueError("source review event timestamps must be append-only and non-decreasing")
            connection.execute(insert(source_review_events).values(
                event_id=event.event_id, source_id=event.source_id, status=event.status.value,
                reviewer=event.reviewer, rationale=event.rationale, recorded_at=event.recorded_at,
            ))

    def current_status(self, source_id: str) -> VerificationStatus:
        with self.engine.connect() as connection:
            source = connection.execute(
                select(source_records.c.verification_status).where(source_records.c.source_id == source_id)
            ).scalar_one_or_none()
            if source is None:
                raise KeyError(f"unknown source: {source_id}")
            latest = connection.execute(
                select(source_review_events.c.status).where(source_review_events.c.source_id == source_id)
                .order_by(source_review_events.c.sequence.desc()).limit(1)
            ).scalar_one_or_none()
            return VerificationStatus(latest or source)

    def is_usable(self, source_id: str, tax_year: int) -> bool:
        with self.engine.connect() as connection:
            years = connection.execute(
                select(source_records.c.tax_years).where(source_records.c.source_id == source_id)
            ).scalar_one_or_none()
        if years is None:
            raise KeyError(f"unknown source: {source_id}")
        return tax_year in years and self.current_status(source_id) is VerificationStatus.REVIEWED

    @staticmethod
    def _source_values(source: SourceRecord) -> dict[str, Any]:
        return {
            "source_id": source.source_id, "title": source.title, "uri": source.uri,
            "category": source.category, "tax_years": list(source.tax_years),
            "publication_date": source.publication_date, "revision_date": source.revision_date,
            "retrieved_at": source.retrieved_at, "content_sha256": source.content_sha256,
            "extraction_status": source.extraction_status,
            "verification_status": source.verification_status.value, "superseded_by": source.superseded_by,
        }


# Taxpayer evidence is stored separately from public IRS source artifacts.
evidence_documents = Table(
    "taxgram_evidence_documents", metadata,
    Column("evidence_id", String(64), primary_key=True),
    Column("tenant_id", String(128), nullable=False),
    Column("taxpayer_id", String(128), nullable=False),
    Column("tax_year", Integer, nullable=False),
    Column("document_type", String(80), nullable=False),
    Column("original_filename", String(180), nullable=False),
    Column("media_type", String(100), nullable=False),
    Column("sha256", String(64), nullable=False),
    Column("size_bytes", Integer, nullable=False),
    Column("storage_key", String(1024), nullable=False),
    Column("received_at", DateTime(timezone=True), nullable=False),
    Column("status", String(40), nullable=False),
)
Index("ix_taxgram_evidence_scope", evidence_documents.c.tenant_id,
      evidence_documents.c.taxpayer_id, evidence_documents.c.tax_year)

evidence_pages = Table(
    "taxgram_evidence_pages", metadata,
    Column("evidence_id", String(64), ForeignKey("taxgram_evidence_documents.evidence_id", ondelete="RESTRICT"),
           primary_key=True),
    Column("page_number", Integer, primary_key=True),
    Column("text", Text, nullable=False),
)

fact_candidates = Table(
    "taxgram_fact_candidates", metadata,
    Column("candidate_id", String(64), primary_key=True),
    Column("tenant_id", String(128), nullable=False),
    Column("taxpayer_id", String(128), nullable=False),
    Column("tax_year", Integer, nullable=False),
    Column("concept_id", String(256), nullable=False),
    Column("value", String(100), nullable=False),
    Column("unit", String(40), nullable=False),
    Column("source_key", String(256), nullable=False, default="default"),
    Column("evidence_id", String(64), ForeignKey("taxgram_evidence_documents.evidence_id", ondelete="RESTRICT"),
           nullable=False),
    Column("page_number", Integer, nullable=False),
    Column("quote", Text, nullable=False),
    Column("field_label", String(300), nullable=False),
    Column("source_value_text", String(100), nullable=False),
    Column("extractor", String(120), nullable=False),
    Column("confidence", String(40), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=True),
)
Index("ix_taxgram_fact_candidate_scope", fact_candidates.c.tenant_id,
      fact_candidates.c.taxpayer_id, fact_candidates.c.tax_year, fact_candidates.c.concept_id,
      fact_candidates.c.source_key)

fact_review_events = Table(
    "taxgram_fact_review_events", metadata,
    Column("sequence", Integer, primary_key=True, autoincrement=True),
    Column("event_id", String(64), nullable=False, unique=True),
    Column("candidate_id", String(64),
           ForeignKey("taxgram_fact_candidates.candidate_id", ondelete="RESTRICT"), nullable=False),
    Column("tenant_id", String(128), nullable=False),
    Column("taxpayer_id", String(128), nullable=False),
    Column("reviewer", String(200), nullable=False),
    Column("decision", String(20), nullable=False),
    Column("rationale", String(4000), nullable=False),
    Column("recorded_at", DateTime(timezone=True), nullable=False),
)
Index("ix_taxgram_fact_review_candidate_time", fact_review_events.c.candidate_id,
      fact_review_events.c.sequence)
