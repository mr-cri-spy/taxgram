from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import create_engine

from taxgram.evidence import (
    EvidenceDocument,
    EvidenceLocator,
    EvidencePage,
    EvidenceStatus,
    FactCandidate,
    FactCandidateStatus,
    FactReviewEvent,
    ReviewDecision,
)
from taxgram.evidence_persistence import SQLAlchemyEvidenceRepository
from taxgram.fact_adapter import ApprovedEvidenceFactAdapter, FactMaterializationStatus
from taxgram.models import FactStatus
from taxgram.persistence import create_schema


@pytest.fixture
def repository():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    create_schema(engine)
    yield SQLAlchemyEvidenceRepository(engine)
    engine.dispose()


def _add_candidate(
    repository: SQLAlchemyEvidenceRepository,
    candidate_id: str,
    evidence_id: str,
    digest: str,
    amount: str,
    source_key: str = "payer-1",
) -> None:
    repository.register_document(
        EvidenceDocument(
            evidence_id=evidence_id, tenant_id="tenant-a", taxpayer_id="taxpayer-1",
            tax_year=2025, document_type="W2", original_filename="w2.pdf",
            media_type="application/pdf", sha256=digest, size_bytes=100,
            storage_key=f"{digest[:2]}/{digest}.pdf", received_at=datetime.now(UTC),
            status=EvidenceStatus.TEXT_EXTRACTED,
        ),
        (EvidencePage(evidence_id, 1, f"Wages, tips, other compensation {amount}"),),
    )
    quote = f"Wages, tips, other compensation {amount}"
    repository.add_candidate(FactCandidate(
        candidate_id=candidate_id, tenant_id="tenant-a", taxpayer_id="taxpayer-1",
        tax_year=2025, concept_id="income.wages", value=Decimal(amount.replace("$", "").replace(",", "")),
        unit="USD", locator=EvidenceLocator(evidence_id, 1, quote, "W-2 Box 1 wages", amount),
        extractor="test-extractor-v1", source_key=source_key,
        confidence=Decimal("0.98"), created_at=datetime.now(UTC),
    ))


def _review(
    repository: SQLAlchemyEvidenceRepository, candidate_id: str, event_id: str,
    decision: ReviewDecision,
) -> None:
    repository.review_candidate(
        FactReviewEvent(
            event_id, candidate_id, "reviewer-1", decision,
            "Checked against original source evidence.", datetime.now(UTC),
        ),
        "tenant-a", "taxpayer-1",
    )


def test_only_approved_single_source_candidate_becomes_verified_fact(repository) -> None:
    _add_candidate(repository, "candidate-1", "evidence-1", "a" * 64, "$85,000.00")
    adapter = ApprovedEvidenceFactAdapter(repository)

    pending = adapter.materialize("candidate-1", "tenant-a", "taxpayer-1", 2025)
    assert pending.status is FactMaterializationStatus.BLOCKED_UNAPPROVED
    assert pending.fact is None

    _review(repository, "candidate-1", "review-1", ReviewDecision.APPROVE)
    result = adapter.materialize("candidate-1", "tenant-a", "taxpayer-1", 2025)

    assert result.status is FactMaterializationStatus.MATERIALIZED
    assert result.fact is not None
    assert result.fact.status is FactStatus.VERIFIED
    assert result.fact.concept_id == "income.wages"
    assert result.fact.value == Decimal("85000.00")
    assert result.fact.evidence_ids == ("evidence-1",)


def test_multiple_w2_payers_are_not_automatically_summed(repository) -> None:
    _add_candidate(repository, "candidate-1", "evidence-1", "a" * 64, "$85,000.00", "employer-1")
    _add_candidate(repository, "candidate-2", "evidence-2", "b" * 64, "$42,000.00", "employer-2")
    _review(repository, "candidate-1", "review-1", ReviewDecision.APPROVE)
    _review(repository, "candidate-2", "review-2", ReviewDecision.APPROVE)

    result = ApprovedEvidenceFactAdapter(repository).materialize(
        "candidate-1", "tenant-a", "taxpayer-1", 2025
    )

    assert result.status is FactMaterializationStatus.BLOCKED_MULTIPLE_SOURCE_KEYS
    assert result.fact is None
    assert len(result.candidate_ids) == 2


def test_duplicate_same_payer_evidence_can_materialize_with_full_lineage(repository) -> None:
    _add_candidate(repository, "candidate-1", "evidence-1", "a" * 64, "$85,000.00", "employer-1")
    _add_candidate(repository, "candidate-2", "evidence-2", "b" * 64, "$85,000.00", "employer-1")
    _review(repository, "candidate-1", "review-1", ReviewDecision.APPROVE)
    _review(repository, "candidate-2", "review-2", ReviewDecision.APPROVE)

    result = ApprovedEvidenceFactAdapter(repository).materialize(
        "candidate-1", "tenant-a", "taxpayer-1", 2025
    )

    assert result.status is FactMaterializationStatus.MATERIALIZED
    assert result.fact is not None
    assert result.fact.value == Decimal("85000.00")
    assert result.fact.evidence_ids == ("evidence-1", "evidence-2")


def test_new_unreviewed_candidate_prevents_partial_materialization(repository) -> None:
    _add_candidate(repository, "candidate-1", "evidence-1", "a" * 64, "$85,000.00")
    _review(repository, "candidate-1", "review-1", ReviewDecision.APPROVE)
    _add_candidate(repository, "candidate-2", "evidence-2", "b" * 64, "$85,000.00")

    result = ApprovedEvidenceFactAdapter(repository).materialize(
        "candidate-1", "tenant-a", "taxpayer-1", 2025
    )

    assert result.status is FactMaterializationStatus.BLOCKED_REVIEW
    assert result.fact is None


def test_conflicting_same_payer_values_cannot_materialize(repository) -> None:
    _add_candidate(repository, "candidate-1", "evidence-1", "a" * 64, "$85,000.00")
    _review(repository, "candidate-1", "review-1", ReviewDecision.APPROVE)
    _add_candidate(repository, "candidate-2", "evidence-2", "b" * 64, "$90,000.00")

    result = ApprovedEvidenceFactAdapter(repository).materialize(
        "candidate-1", "tenant-a", "taxpayer-1", 2025
    )

    assert result.status is FactMaterializationStatus.BLOCKED_CONFLICT
    assert result.fact is None


def test_rejected_candidate_cannot_materialize(repository) -> None:
    _add_candidate(repository, "candidate-1", "evidence-1", "a" * 64, "$85,000.00")
    _review(repository, "candidate-1", "review-1", ReviewDecision.REJECT)

    result = ApprovedEvidenceFactAdapter(repository).materialize(
        "candidate-1", "tenant-a", "taxpayer-1", 2025
    )

    assert result.status is FactMaterializationStatus.BLOCKED_REJECTED
    assert result.fact is None


def test_candidate_materialization_respects_tenant_scope(repository) -> None:
    _add_candidate(repository, "candidate-1", "evidence-1", "a" * 64, "$85,000.00")
    _review(repository, "candidate-1", "review-1", ReviewDecision.APPROVE)

    result = ApprovedEvidenceFactAdapter(repository).materialize(
        "candidate-1", "tenant-b", "taxpayer-1", 2025
    )

    assert result.status is FactMaterializationStatus.NOT_FOUND
    assert result.fact is None
