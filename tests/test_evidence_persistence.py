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
from taxgram.persistence import create_schema


def _document(evidence_id: str, digest: str, taxpayer: str = "taxpayer-1") -> EvidenceDocument:
    return EvidenceDocument(
        evidence_id=evidence_id, tenant_id="tenant-a", taxpayer_id=taxpayer, tax_year=2025,
        document_type="W2", original_filename="w2.pdf", media_type="application/pdf",
        sha256=digest, size_bytes=100, storage_key=f"{digest[:2]}/{digest}.pdf",
        received_at=datetime.now(UTC), status=EvidenceStatus.TEXT_EXTRACTED,
    )


def _candidate(candidate_id: str, evidence_id: str, amount: str,
               taxpayer: str = "taxpayer-1", source_key: str = "default") -> FactCandidate:
    quote = f"Wages, tips, other compensation {amount}"
    return FactCandidate(
        candidate_id=candidate_id, tenant_id="tenant-a", taxpayer_id=taxpayer,
        tax_year=2025, concept_id="income.wages", value=Decimal(amount.replace("$", "").replace(",", "")),
        unit="USD", locator=EvidenceLocator(evidence_id, 1, quote, "W-2 Box 1 wages", amount),
        extractor="test-extractor-v1", source_key=source_key, created_at=datetime.now(UTC),
    )


@pytest.fixture
def repository():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    create_schema(engine)
    yield SQLAlchemyEvidenceRepository(engine)
    engine.dispose()


def _register(repository: SQLAlchemyEvidenceRepository, evidence_id: str,
              digest: str, amount: str) -> None:
    document = _document(evidence_id, digest)
    repository.register_document(
        document,
        (EvidencePage(evidence_id, 1, f"Wages, tips, other compensation {amount}"),),
    )


def test_persists_evidence_pages_and_fact_candidates(repository) -> None:
    _register(repository, "evidence-1", "a" * 64, "$85,000.00")
    candidate = _candidate("candidate-1", "evidence-1", "$85,000.00")

    saved, conflicts = repository.add_candidate(candidate)

    assert saved == candidate
    assert conflicts == ()
    assert repository.current_status("candidate-1", "tenant-a", "taxpayer-1") is FactCandidateStatus.PENDING
    assert repository.candidates_for_taxpayer("tenant-a", "taxpayer-1", 2025) == (candidate,)
    assert repository.candidates_for_taxpayer("tenant-b", "taxpayer-1", 2025) == ()


def test_database_conflicts_block_approval_until_rejected(repository) -> None:
    _register(repository, "evidence-1", "a" * 64, "$85,000.00")
    _register(repository, "evidence-2", "b" * 64, "$90,000.00")
    repository.add_candidate(_candidate("candidate-1", "evidence-1", "$85,000.00"))
    _, conflicts = repository.add_candidate(_candidate("candidate-2", "evidence-2", "$90,000.00"))
    assert len(conflicts) == 1
    assert set(conflicts[0].values) == {Decimal("85000.00"), Decimal("90000.00")}

    approve = FactReviewEvent(
        "review-1", "candidate-1", "reviewer-1", ReviewDecision.APPROVE,
        "Reviewed original evidence.", datetime.now(UTC),
    )
    with pytest.raises(ValueError, match="reconciled"):
        repository.review_candidate(approve, "tenant-a", "taxpayer-1")

    reject = FactReviewEvent(
        "review-2", "candidate-2", "reviewer-1", ReviewDecision.REJECT,
        "Superseded statement.", datetime.now(UTC),
    )
    assert repository.review_candidate(reject, "tenant-a", "taxpayer-1") is FactCandidateStatus.REJECTED
    assert repository.review_candidate(approve, "tenant-a", "taxpayer-1") is FactCandidateStatus.APPROVED


def test_repository_requires_tenant_and_taxpayer_scope(repository) -> None:
    _register(repository, "evidence-1", "a" * 64, "$85,000.00")
    repository.add_candidate(_candidate("candidate-1", "evidence-1", "$85,000.00"))
    event = FactReviewEvent(
        "review-1", "candidate-1", "reviewer-1", ReviewDecision.REJECT,
        "Wrong scope test.", datetime.now(UTC),
    )
    with pytest.raises(KeyError, match="authorized taxpayer scope"):
        repository.review_candidate(event, "tenant-b", "taxpayer-1")
    with pytest.raises(KeyError, match="authorized taxpayer scope"):
        repository.current_status("candidate-1", "tenant-a", "taxpayer-2")


def test_evidence_registration_is_idempotent_but_page_text_is_immutable(repository) -> None:
    document = _document("evidence-1", "a" * 64)
    page = EvidencePage("evidence-1", 1, "Wages $85,000.00")
    repository.register_document(document, (page,))
    repository.register_document(document, (page,))
    with pytest.raises(ValueError, match="immutable stored text"):
        repository.register_document(document, (EvidencePage("evidence-1", 1, "changed text"),))


def test_repository_keeps_multiple_employer_wages_as_distinct_components(repository) -> None:
    _register(repository, "evidence-1", "a" * 64, "$85,000.00")
    _register(repository, "evidence-2", "b" * 64, "$42,000.00")
    _, first_conflicts = repository.add_candidate(
        _candidate("candidate-1", "evidence-1", "$85,000.00", source_key="employer-ein-1")
    )
    _, second_conflicts = repository.add_candidate(
        _candidate("candidate-2", "evidence-2", "$42,000.00", source_key="employer-ein-2")
    )
    assert first_conflicts == ()
    assert second_conflicts == ()
