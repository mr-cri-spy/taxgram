"""SQLAlchemy persistence for taxpayer evidence and append-only fact review events."""
from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Mapping

from sqlalchemy import insert, select
from sqlalchemy.engine import Connection, Engine

from .evidence import (
    EvidenceDocument,
    EvidenceLocator,
    EvidencePage,
    FactCandidate,
    FactCandidateStatus,
    FactConflict,
    FactReviewEvent,
    ReviewDecision,
    _safe_identity,
    parse_source_decimal,
)
from .persistence import evidence_documents, evidence_pages, fact_candidates, fact_review_events


def _aware(value: datetime | None) -> datetime | None:
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value


def _candidate_from_row(values: Mapping[str, Any]) -> FactCandidate:
    return FactCandidate(
        candidate_id=values["candidate_id"],
        tenant_id=values["tenant_id"],
        taxpayer_id=values["taxpayer_id"],
        tax_year=values["tax_year"],
        concept_id=values["concept_id"],
        value=Decimal(values["value"]),
        unit=values["unit"],
        source_key=values["source_key"],
        locator=EvidenceLocator(
            values["evidence_id"], values["page_number"], values["quote"],
            values["field_label"], values["source_value_text"],
        ),
        extractor=values["extractor"],
        confidence=Decimal(values["confidence"]) if values["confidence"] is not None else None,
        created_at=_aware(values["created_at"]),
    )


class SQLAlchemyEvidenceRepository:
    """Durable evidence metadata, page text, fact candidates and review history.

    Authentication is deliberately outside this repository. Every read and write
    requires explicit tenant and taxpayer scope; callers must pass identities from
    an authenticated authorization context.
    """

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def register_document(
        self, document: EvidenceDocument, pages: tuple[EvidencePage, ...]
    ) -> None:
        tenant = _safe_identity(document.tenant_id, "tenant_id")
        taxpayer = _safe_identity(document.taxpayer_id, "taxpayer_id")
        if not pages or any(page.evidence_id != document.evidence_id for page in pages):
            raise ValueError("all pages must belong to the evidence document")
        if {page.page_number for page in pages} != set(range(1, len(pages) + 1)):
            raise ValueError("evidence pages must be contiguous and 1-based")
        with self.engine.begin() as connection:
            existing = connection.execute(
                select(evidence_documents).where(
                    evidence_documents.c.evidence_id == document.evidence_id
                )
            ).mappings().one_or_none()
            if existing is not None:
                if any(existing[key] != value for key, value in {
                    "tenant_id": tenant, "taxpayer_id": taxpayer, "tax_year": document.tax_year,
                    "sha256": document.sha256, "size_bytes": document.size_bytes,
                    "storage_key": document.storage_key,
                }.items()):
                    raise ValueError("evidence ID already exists with different immutable metadata")
                stored_pages = connection.execute(
                    select(evidence_pages.c.page_number, evidence_pages.c.text)
                    .where(evidence_pages.c.evidence_id == document.evidence_id)
                    .order_by(evidence_pages.c.page_number)
                ).all()
                expected_pages = [(page.page_number, page.text) for page in pages]
                if [(row.page_number, row.text) for row in stored_pages] != expected_pages:
                    raise ValueError("existing evidence pages differ from immutable stored text")
                return
            connection.execute(insert(evidence_documents).values(
                evidence_id=document.evidence_id, tenant_id=tenant, taxpayer_id=taxpayer,
                tax_year=document.tax_year, document_type=document.document_type,
                original_filename=document.original_filename, media_type=document.media_type,
                sha256=document.sha256, size_bytes=document.size_bytes,
                storage_key=document.storage_key, received_at=document.received_at,
                status=document.status.value,
            ))
            connection.execute(insert(evidence_pages), [
                {"evidence_id": page.evidence_id, "page_number": page.page_number, "text": page.text}
                for page in pages
            ])

    def add_candidate(self, candidate: FactCandidate) -> tuple[FactCandidate, tuple[FactConflict, ...]]:
        with self.engine.begin() as connection:
            document = connection.execute(
                select(evidence_documents).where(
                    evidence_documents.c.evidence_id == candidate.locator.evidence_id
                )
            ).mappings().one_or_none()
            if document is None:
                raise KeyError("candidate references unknown evidence")
            if (document["tenant_id"], document["taxpayer_id"], document["tax_year"]) != (
                candidate.tenant_id, candidate.taxpayer_id, candidate.tax_year
            ):
                raise PermissionError("candidate scope does not match its evidence document")
            page = connection.execute(
                select(evidence_pages.c.text).where(
                    evidence_pages.c.evidence_id == candidate.locator.evidence_id,
                    evidence_pages.c.page_number == candidate.locator.page_number,
                )
            ).scalar_one_or_none()
            if page is None:
                raise ValueError("candidate references an unknown evidence page")
            if candidate.locator.quote not in page:
                raise ValueError("evidence quote is not present verbatim on the referenced page")
            if parse_source_decimal(candidate.locator.source_value_text) != candidate.value:
                raise ValueError("normalized candidate value does not match the cited source value")

            existing = connection.execute(
                select(fact_candidates).where(
                    fact_candidates.c.candidate_id == candidate.candidate_id
                )
            ).mappings().one_or_none()
            if existing is not None:
                saved = _candidate_from_row(existing)
                if saved != candidate:
                    raise ValueError("candidate identity already exists with different content")
            else:
                connection.execute(insert(fact_candidates).values(
                    candidate_id=candidate.candidate_id, tenant_id=candidate.tenant_id,
                    taxpayer_id=candidate.taxpayer_id, tax_year=candidate.tax_year,
                    concept_id=candidate.concept_id, value=str(candidate.value), unit=candidate.unit,
                    source_key=candidate.source_key, evidence_id=candidate.locator.evidence_id,
                    page_number=candidate.locator.page_number, quote=candidate.locator.quote,
                    field_label=candidate.locator.field_label,
                    source_value_text=candidate.locator.source_value_text,
                    extractor=candidate.extractor,
                    confidence=str(candidate.confidence) if candidate.confidence is not None else None,
                    created_at=candidate.created_at,
                ))
                saved = candidate
            conflicts = self._conflicts(connection, candidate)
            return saved, conflicts

    def review_candidate(
        self, event: FactReviewEvent, tenant_id: str, taxpayer_id: str
    ) -> FactCandidateStatus:
        tenant = _safe_identity(tenant_id, "tenant_id")
        taxpayer = _safe_identity(taxpayer_id, "taxpayer_id")
        with self.engine.begin() as connection:
            candidate = connection.execute(
                select(fact_candidates).where(
                    fact_candidates.c.candidate_id == event.candidate_id,
                    fact_candidates.c.tenant_id == tenant,
                    fact_candidates.c.taxpayer_id == taxpayer,
                )
            ).mappings().one_or_none()
            if candidate is None:
                raise KeyError("candidate not found in the authorized taxpayer scope")
            latest = connection.execute(
                select(fact_review_events.c.decision, fact_review_events.c.recorded_at)
                .where(fact_review_events.c.candidate_id == event.candidate_id)
                .order_by(fact_review_events.c.sequence.desc()).limit(1)
            ).one_or_none()
            if latest is not None:
                raise ValueError("candidate has already received a terminal review decision")
            if event.decision is ReviewDecision.APPROVE:
                probe = _candidate_from_row(candidate)
                if self._conflicts(connection, probe):
                    raise ValueError("conflicting fact candidates must be reconciled before approval")
            connection.execute(insert(fact_review_events).values(
                event_id=event.event_id, candidate_id=event.candidate_id,
                tenant_id=tenant, taxpayer_id=taxpayer, reviewer=event.reviewer,
                decision=event.decision.value, rationale=event.rationale,
                recorded_at=event.recorded_at,
            ))
            return (FactCandidateStatus.APPROVED if event.decision is ReviewDecision.APPROVE
                    else FactCandidateStatus.REJECTED)

    def current_status(
        self, candidate_id: str, tenant_id: str, taxpayer_id: str
    ) -> FactCandidateStatus:
        tenant = _safe_identity(tenant_id, "tenant_id")
        taxpayer = _safe_identity(taxpayer_id, "taxpayer_id")
        with self.engine.connect() as connection:
            exists = connection.execute(
                select(fact_candidates.c.candidate_id).where(
                    fact_candidates.c.candidate_id == candidate_id,
                    fact_candidates.c.tenant_id == tenant,
                    fact_candidates.c.taxpayer_id == taxpayer,
                )
            ).scalar_one_or_none()
            if exists is None:
                raise KeyError("candidate not found in the authorized taxpayer scope")
            decision = connection.execute(
                select(fact_review_events.c.decision)
                .where(fact_review_events.c.candidate_id == candidate_id)
                .order_by(fact_review_events.c.sequence.desc()).limit(1)
            ).scalar_one_or_none()
        if decision is None:
            return FactCandidateStatus.PENDING
        return (FactCandidateStatus.APPROVED if decision == ReviewDecision.APPROVE.value
                else FactCandidateStatus.REJECTED)

    def conflicts_for(
        self, candidate_id: str, tenant_id: str, taxpayer_id: str
    ) -> tuple[FactConflict, ...]:
        tenant = _safe_identity(tenant_id, "tenant_id")
        taxpayer = _safe_identity(taxpayer_id, "taxpayer_id")
        with self.engine.connect() as connection:
            row = connection.execute(
                select(fact_candidates).where(
                    fact_candidates.c.candidate_id == candidate_id,
                    fact_candidates.c.tenant_id == tenant,
                    fact_candidates.c.taxpayer_id == taxpayer,
                )
            ).mappings().one_or_none()
            if row is None:
                raise KeyError("candidate not found in the authorized taxpayer scope")
            return self._conflicts(connection, _candidate_from_row(row))

    def candidates_for_taxpayer(
        self, tenant_id: str, taxpayer_id: str, tax_year: int
    ) -> tuple[FactCandidate, ...]:
        tenant = _safe_identity(tenant_id, "tenant_id")
        taxpayer = _safe_identity(taxpayer_id, "taxpayer_id")
        with self.engine.connect() as connection:
            rows = connection.execute(
                select(fact_candidates).where(
                    fact_candidates.c.tenant_id == tenant,
                    fact_candidates.c.taxpayer_id == taxpayer,
                    fact_candidates.c.tax_year == tax_year,
                ).order_by(fact_candidates.c.concept_id, fact_candidates.c.candidate_id)
            ).mappings().all()
        return tuple(_candidate_from_row(row) for row in rows)

    def _conflicts(self, connection: Connection, candidate: FactCandidate) -> tuple[FactConflict, ...]:
        rows = connection.execute(
            select(fact_candidates).where(
                fact_candidates.c.tenant_id == candidate.tenant_id,
                fact_candidates.c.taxpayer_id == candidate.taxpayer_id,
                fact_candidates.c.tax_year == candidate.tax_year,
                fact_candidates.c.concept_id == candidate.concept_id,
                fact_candidates.c.unit == candidate.unit,
                fact_candidates.c.source_key == candidate.source_key,
            )
        ).mappings().all()
        active: list[FactCandidate] = []
        for row in rows:
            item = _candidate_from_row(row)
            decision = connection.execute(
                select(fact_review_events.c.decision)
                .where(fact_review_events.c.candidate_id == item.candidate_id)
                .order_by(fact_review_events.c.sequence.desc()).limit(1)
            ).scalar_one_or_none()
            if decision != ReviewDecision.REJECT.value:
                active.append(item)
        values = tuple(sorted({item.value for item in active}))
        if len(values) <= 1:
            return ()
        return (FactConflict(
            tenant_id=candidate.tenant_id, taxpayer_id=candidate.taxpayer_id,
            tax_year=candidate.tax_year, concept_id=candidate.concept_id,
            unit=candidate.unit, source_key=candidate.source_key,
            candidate_ids=tuple(sorted(item.candidate_id for item in active)),
            values=values,
        ),)
