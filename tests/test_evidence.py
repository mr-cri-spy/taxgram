from datetime import UTC, datetime
from dataclasses import replace
from decimal import Decimal
import hashlib
import io

import pytest
from pypdf import PdfWriter

from taxgram.evidence import (
    EvidenceDocument,
    EvidenceLocator,
    EvidencePage,
    EvidenceStatus,
    EvidenceWorkspace,
    FactCandidate,
    FactCandidateStatus,
    FactReviewEvent,
    FilesystemEvidenceVault,
    ReviewDecision,
    parse_source_decimal,
)


def blank_pdf(page_count: int = 1) -> bytes:
    writer = PdfWriter()
    for _ in range(page_count):
        writer.add_blank_page(width=612, height=792)
    stream = io.BytesIO()
    writer.write(stream)
    return stream.getvalue()


def _document(evidence_id: str, taxpayer: str, digest: str) -> EvidenceDocument:
    return EvidenceDocument(
        evidence_id=evidence_id, tenant_id="tenant-a", taxpayer_id=taxpayer, tax_year=2025,
        document_type="W2", original_filename="w2.pdf", media_type="application/pdf",
        sha256=digest, size_bytes=100, storage_key=f"{digest[:2]}/{digest}.pdf",
        received_at=datetime.now(UTC), status=EvidenceStatus.TEXT_EXTRACTED,
    )


def _candidate(
    candidate_id: str, evidence_id: str, taxpayer: str, source_amount: str,
    source_key: str = "default",
) -> FactCandidate:
    quote = f"Wages, tips, other compensation {source_amount}"
    return FactCandidate(
        candidate_id=candidate_id, tenant_id="tenant-a", taxpayer_id=taxpayer, tax_year=2025,
        concept_id="income.wages", value=parse_source_decimal(source_amount), unit="USD",
        locator=EvidenceLocator(evidence_id, 1, quote, "W-2 Box 1 wages", source_amount),
        extractor="test-extractor-v1", source_key=source_key,
        confidence=Decimal("0.99"), created_at=datetime.now(UTC),
    )


def test_vault_stores_pdf_content_addressed_and_reads_only_matching_scope(tmp_path) -> None:
    content = blank_pdf(2)
    vault = FilesystemEvidenceVault(tmp_path)
    document, pages = vault.store_pdf("tenant-a", "taxpayer-1", 2025, "W2", "../../w2.pdf", content)

    assert document.sha256 == hashlib.sha256(content).hexdigest()
    assert document.original_filename == "w2.pdf"
    assert document.status is EvidenceStatus.NEEDS_OCR
    assert [page.page_number for page in pages] == [1, 2]
    assert vault.read_pdf(document, "tenant-a", "taxpayer-1") == content
    with pytest.raises(PermissionError):
        vault.read_pdf(document, "tenant-b", "taxpayer-1")
    with pytest.raises(PermissionError):
        vault.read_pdf(document, "tenant-a", "another-taxpayer")


def test_vault_rejects_non_pdf_oversize_and_unsafe_identity(tmp_path) -> None:
    vault = FilesystemEvidenceVault(tmp_path, max_bytes=10)
    with pytest.raises(ValueError, match="PDF"):
        vault.store_pdf("tenant-a", "taxpayer-1", 2025, "W2", "w2.pdf", b"not a pdf")
    with pytest.raises(ValueError, match="size limit"):
        vault.store_pdf("tenant-a", "taxpayer-1", 2025, "W2", "w2.pdf", blank_pdf())
    with pytest.raises(ValueError, match="safe identifier"):
        FilesystemEvidenceVault(tmp_path / "other").store_pdf(
            "../tenant", "taxpayer-1", 2025, "W2", "w2.pdf", blank_pdf()
        )


def test_source_decimal_parses_parenthesized_negative_and_rejects_invalid() -> None:
    assert parse_source_decimal("$85,000.00") == Decimal("85000.00")
    assert parse_source_decimal("(1,250.50)") == Decimal("-1250.50")
    with pytest.raises(ValueError):
        parse_source_decimal("not an amount")


def test_fact_candidate_requires_verbatim_page_evidence_and_matching_amount() -> None:
    workspace = EvidenceWorkspace()
    document = _document("evidence-1", "taxpayer-1", "a" * 64)
    page = EvidencePage("evidence-1", 1, "Wages, tips, other compensation $85,000.00")
    workspace.register_document(document, (page,))

    candidate = _candidate("candidate-1", "evidence-1", "taxpayer-1", "$85,000.00")
    saved, conflicts = workspace.submit_candidate(candidate)

    assert saved == candidate
    assert conflicts == ()
    wrong_quote = FactCandidate(
        candidate_id="candidate-bad", tenant_id="tenant-a", taxpayer_id="taxpayer-1",
        tax_year=2025, concept_id="income.wages", value=Decimal("85000"), unit="USD",
        locator=EvidenceLocator("evidence-1", 1, "invented quote $85,000.00",
                                 "W-2 Box 1 wages", "$85,000.00"),
        extractor="test", created_at=datetime.now(UTC),
    )
    with pytest.raises(ValueError, match="not present verbatim"):
        workspace.submit_candidate(wrong_quote)


def test_conflicting_candidates_block_approval_until_reconciled() -> None:
    workspace = EvidenceWorkspace()
    for evidence_id, digest, amount in (
        ("evidence-1", "a" * 64, "$85,000.00"),
        ("evidence-2", "b" * 64, "$90,000.00"),
    ):
        workspace.register_document(
            _document(evidence_id, "taxpayer-1", digest),
            (EvidencePage(evidence_id, 1, f"Wages, tips, other compensation {amount}"),),
        )
        workspace.submit_candidate(_candidate(
            f"candidate-{evidence_id}", evidence_id, "taxpayer-1", amount
        ))

    conflicts = workspace.conflicts_for("candidate-evidence-1")
    assert len(conflicts) == 1
    assert set(conflicts[0].values) == {Decimal("85000.00"), Decimal("90000.00")}
    event = FactReviewEvent(
        "review-1", "candidate-evidence-1", "reviewer-1", ReviewDecision.APPROVE,
        "Reviewed against the source document.", datetime.now(UTC),
    )
    with pytest.raises(ValueError, match="reconciled"):
        workspace.review_candidate(event, "tenant-a", "taxpayer-1")


def test_rejecting_conflicting_candidate_allows_review_of_remaining_candidate() -> None:
    workspace = EvidenceWorkspace()
    for evidence_id, digest, amount in (
        ("evidence-1", "a" * 64, "$85,000.00"),
        ("evidence-2", "b" * 64, "$90,000.00"),
    ):
        workspace.register_document(
            _document(evidence_id, "taxpayer-1", digest),
            (EvidencePage(evidence_id, 1, f"Wages, tips, other compensation {amount}"),),
        )
        workspace.submit_candidate(_candidate(
            f"candidate-{evidence_id}", evidence_id, "taxpayer-1", amount
        ))

    rejected = FactReviewEvent(
        "review-2", "candidate-evidence-2", "reviewer-1", ReviewDecision.REJECT,
        "Duplicate document was not the controlling statement.", datetime.now(UTC),
    )
    assert workspace.review_candidate(rejected, "tenant-a", "taxpayer-1") is FactCandidateStatus.REJECTED
    approved = FactReviewEvent(
        "review-3", "candidate-evidence-1", "reviewer-1", ReviewDecision.APPROVE,
        "Verified against the original W-2.", datetime.now(UTC),
    )
    assert workspace.review_candidate(approved, "tenant-a", "taxpayer-1") is FactCandidateStatus.APPROVED
    assert len(workspace.review_events("candidate-evidence-1")) == 1


def test_review_and_candidate_listing_enforce_tenant_taxpayer_scope() -> None:
    workspace = EvidenceWorkspace()
    workspace.register_document(
        _document("evidence-1", "taxpayer-1", "a" * 64),
        (EvidencePage("evidence-1", 1, "Wages, tips, other compensation $85,000.00"),),
    )
    workspace.submit_candidate(_candidate("candidate-1", "evidence-1", "taxpayer-1", "$85,000.00"))
    event = FactReviewEvent(
        "review-1", "candidate-1", "reviewer-1", ReviewDecision.REJECT,
        "Not the right record.", datetime.now(UTC),
    )
    with pytest.raises(PermissionError):
        workspace.review_candidate(event, "tenant-b", "taxpayer-1")
    assert workspace.candidates_for_taxpayer("tenant-b", "taxpayer-1", 2025) == ()
    assert len(workspace.candidates_for_taxpayer("tenant-a", "taxpayer-1", 2025)) == 1


def test_distinct_w2_payers_are_separate_components_not_conflicts() -> None:
    workspace = EvidenceWorkspace()
    for evidence_id, digest, amount, payer in (
        ("evidence-1", "a" * 64, "$85,000.00", "employer-ein-1"),
        ("evidence-2", "b" * 64, "$42,000.00", "employer-ein-2"),
    ):
        workspace.register_document(
            _document(evidence_id, "taxpayer-1", digest),
            (EvidencePage(evidence_id, 1, f"Wages, tips, other compensation {amount}"),),
        )
        _, conflicts = workspace.submit_candidate(
            _candidate(f"candidate-{evidence_id}", evidence_id, "taxpayer-1", amount, payer)
        )
        assert conflicts == ()


def test_vault_rejects_forged_cross_tenant_storage_reference(tmp_path) -> None:
    content = blank_pdf()
    vault = FilesystemEvidenceVault(tmp_path)
    other_document, _ = vault.store_pdf("tenant-b", "taxpayer-2", 2025, "W2", "w2.pdf", content)
    forged = replace(other_document, tenant_id="tenant-a", taxpayer_id="taxpayer-1")

    with pytest.raises(PermissionError, match="identity or storage partition"):
        vault.read_pdf(forged, "tenant-a", "taxpayer-1")
