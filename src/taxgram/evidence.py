"""Tenant-scoped taxpayer evidence vault and human-reviewed fact candidates.

This module stores evidence separately from public IRS source documents. It does not
infer tax treatment: extracted values remain candidates until reviewed, and conflicting
candidates are never resolved automatically.
"""
from __future__ import annotations

import hashlib
import os
import re
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from io import BytesIO
from pathlib import Path, PurePosixPath

from pypdf import PdfReader


class EvidenceStatus(StrEnum):
    RECEIVED = "received"
    TEXT_EXTRACTED = "text_extracted"
    PARTIAL_OCR_REQUIRED = "partial_ocr_required"
    NEEDS_OCR = "needs_ocr"
    REVIEW_REQUIRED = "review_required"


class FactCandidateStatus(StrEnum):
    PENDING = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class ReviewDecision(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"


SUPPORTED_DOCUMENT_TYPES = frozenset({
    "W2", "1099_INT", "1099_DIV", "1099_B", "1099_NEC", "1099_MISC",
    "1099_R", "1099_G", "1098", "1098_T", "1098_E", "1095_A",
    "PREPARED_RETURN", "K1", "BROKER_STATEMENT", "PROPERTY_CLOSING_STATEMENT", "RECEIPT", "OTHER",
})


@dataclass(frozen=True, slots=True)
class EvidenceDocument:
    evidence_id: str
    tenant_id: str
    taxpayer_id: str
    tax_year: int
    document_type: str
    original_filename: str
    media_type: str
    sha256: str
    size_bytes: int
    storage_key: str
    received_at: datetime
    status: EvidenceStatus = EvidenceStatus.RECEIVED

    def __post_init__(self) -> None:
        for name in ("evidence_id", "tenant_id", "taxpayer_id", "document_type", "original_filename"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} must not be blank")
        if self.document_type not in SUPPORTED_DOCUMENT_TYPES:
            raise ValueError("unsupported taxpayer document type")
        if not 1900 <= self.tax_year <= 2200:
            raise ValueError("invalid tax year")
        if self.media_type != "application/pdf":
            raise ValueError("only PDF evidence is currently supported")
        if not re.fullmatch(r"[a-f0-9]{64}", self.sha256):
            raise ValueError("sha256 must be a lowercase SHA-256 digest")
        if self.size_bytes <= 0:
            raise ValueError("evidence document must not be empty")
        storage_path = PurePosixPath(self.storage_key)
        if storage_path.is_absolute() or ".." in storage_path.parts or storage_path.suffix.lower() != ".pdf":
            raise ValueError("storage_key must be a safe relative PDF path")
        if self.received_at.tzinfo is None or self.received_at.utcoffset() is None:
            raise ValueError("received_at must be timezone-aware")


@dataclass(frozen=True, slots=True)
class EvidencePage:
    evidence_id: str
    page_number: int
    text: str

    def __post_init__(self) -> None:
        if self.page_number <= 0:
            raise ValueError("page numbers are 1-based and must be positive")


@dataclass(frozen=True, slots=True)
class EvidenceLocator:
    evidence_id: str
    page_number: int
    quote: str
    field_label: str
    source_value_text: str

    def __post_init__(self) -> None:
        if self.page_number <= 0:
            raise ValueError("page numbers are 1-based and must be positive")
        if not self.quote.strip() or not self.field_label.strip() or not self.source_value_text.strip():
            raise ValueError("evidence quote, field label and source value text are required")
        if self.source_value_text not in self.quote:
            raise ValueError("source value text must be contained in the evidence quote")


@dataclass(frozen=True, slots=True)
class FactCandidate:
    candidate_id: str
    tenant_id: str
    taxpayer_id: str
    tax_year: int
    concept_id: str
    value: Decimal
    unit: str
    locator: EvidenceLocator
    extractor: str
    source_key: str = "default"
    confidence: Decimal | None = None
    created_at: datetime | None = None

    def __post_init__(self) -> None:
        for name in ("candidate_id", "tenant_id", "taxpayer_id", "concept_id", "unit", "extractor", "source_key"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} must not be blank")
        if not 1900 <= self.tax_year <= 2200:
            raise ValueError("invalid tax year")
        if not self.value.is_finite():
            raise ValueError("fact candidate value must be finite")
        if self.confidence is not None and not Decimal("0") <= self.confidence <= Decimal("1"):
            raise ValueError("confidence must be between 0 and 1")
        if self.created_at and (self.created_at.tzinfo is None or self.created_at.utcoffset() is None):
            raise ValueError("created_at must be timezone-aware")


@dataclass(frozen=True, slots=True)
class FactReviewEvent:
    event_id: str
    candidate_id: str
    reviewer: str
    decision: ReviewDecision
    rationale: str
    recorded_at: datetime

    def __post_init__(self) -> None:
        if any(not value.strip() for value in (self.event_id, self.candidate_id, self.reviewer, self.rationale)):
            raise ValueError("review event identity, reviewer and rationale are required")
        if self.recorded_at.tzinfo is None or self.recorded_at.utcoffset() is None:
            raise ValueError("review timestamp must be timezone-aware")


@dataclass(frozen=True, slots=True)
class FactConflict:
    tenant_id: str
    taxpayer_id: str
    tax_year: int
    concept_id: str
    unit: str
    source_key: str
    candidate_ids: tuple[str, ...]
    values: tuple[Decimal, ...]


def _evidence_identity(tenant_id: str, taxpayer_id: str, tax_year: int,
                      document_type: str, digest: str) -> str:
    return hashlib.sha256(
        f"{tenant_id}:{taxpayer_id}:{tax_year}:{document_type}:{digest}".encode()
    ).hexdigest()


def _safe_identity(value: str, label: str) -> str:
    normalized = value.strip()
    if not normalized or len(normalized) > 128 or not re.fullmatch(r"[A-Za-z0-9_.-]+", normalized):
        raise ValueError(f"{label} must use 1-128 safe identifier characters")
    return normalized


def _safe_filename(filename: str) -> str:
    name = Path(filename.replace("\\", "/")).name.strip()
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)[:180]
    if not name or name in {".", ".."}:
        raise ValueError("invalid evidence filename")
    return name


class FilesystemEvidenceVault:
    """Private content-addressed PDF storage, partitioned by tenant and taxpayer."""

    def __init__(self, root: str | Path, max_bytes: int = 20 * 1024 * 1024,
                 max_pages: int = 500) -> None:
        self.root = Path(root).expanduser().resolve()
        self.max_bytes = max_bytes
        self.max_pages = max_pages
        if max_bytes <= 0 or max_pages <= 0:
            raise ValueError("storage limits must be positive")
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)

    def store_pdf(
        self, tenant_id: str, taxpayer_id: str, tax_year: int, document_type: str,
        filename: str, content: bytes,
    ) -> tuple[EvidenceDocument, tuple[EvidencePage, ...]]:
        tenant = _safe_identity(tenant_id, "tenant_id")
        taxpayer = _safe_identity(taxpayer_id, "taxpayer_id")
        safe_name = _safe_filename(filename)
        if document_type not in SUPPORTED_DOCUMENT_TYPES:
            raise ValueError("unsupported taxpayer document type")
        if not 1900 <= tax_year <= 2200:
            raise ValueError("invalid tax year")
        if not isinstance(content, bytes) or not content.startswith(b"%PDF-"):
            raise ValueError("taxpayer evidence must be a PDF")
        if not content or len(content) > self.max_bytes:
            raise ValueError("taxpayer evidence is empty or exceeds the configured size limit")

        reader = PdfReader(BytesIO(content), strict=False)
        if reader.is_encrypted:
            raise ValueError("encrypted taxpayer evidence is not supported")
        if not reader.pages or len(reader.pages) > self.max_pages:
            raise ValueError("PDF page count is empty or exceeds the configured limit")

        digest = hashlib.sha256(content).hexdigest()
        tenant_partition = hashlib.sha256(tenant.encode()).hexdigest()[:24]
        taxpayer_partition = hashlib.sha256(taxpayer.encode()).hexdigest()[:24]
        relative = Path(tenant_partition) / taxpayer_partition / digest[:2] / f"{digest}.pdf"
        destination = self.root / relative
        destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not destination.parent.resolve().is_relative_to(self.root):
            raise ValueError("evidence storage path escaped configured root")
        if destination.exists():
            existing = destination.read_bytes()
            if hashlib.sha256(existing).hexdigest() != digest:
                raise ValueError("existing evidence object failed integrity check")
        else:
            fd, temporary = tempfile.mkstemp(prefix=".taxgram-evidence-", dir=destination.parent)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(content)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.chmod(temporary, 0o600)
                os.replace(temporary, destination)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)

        pages = tuple(
            EvidencePage(
                evidence_id=_evidence_identity(tenant, taxpayer, tax_year, document_type, digest),
                page_number=index,
                text=(page.extract_text(extraction_mode="layout") or "").replace("\x00", "").strip(),
            )
            for index, page in enumerate(reader.pages, start=1)
        )
        evidence_id = pages[0].evidence_id
        document = EvidenceDocument(
            evidence_id=evidence_id, tenant_id=tenant, taxpayer_id=taxpayer, tax_year=tax_year,
            document_type=document_type, original_filename=safe_name, media_type="application/pdf",
            sha256=digest, size_bytes=len(content), storage_key=relative.as_posix(),
            received_at=datetime.now(UTC),
            status=(EvidenceStatus.TEXT_EXTRACTED if all(page.text for page in pages)
                    else EvidenceStatus.PARTIAL_OCR_REQUIRED if any(page.text for page in pages)
                    else EvidenceStatus.NEEDS_OCR),
        )
        return document, pages

    def read_pdf(self, document: EvidenceDocument, tenant_id: str, taxpayer_id: str) -> bytes:
        if document.tenant_id != _safe_identity(tenant_id, "tenant_id"):
            raise PermissionError("evidence belongs to a different tenant")
        taxpayer = _safe_identity(taxpayer_id, "taxpayer_id")
        if document.taxpayer_id != taxpayer:
            raise PermissionError("evidence belongs to a different taxpayer")
        expected_id = _evidence_identity(
            document.tenant_id, document.taxpayer_id, document.tax_year,
            document.document_type, document.sha256,
        )
        tenant_partition = hashlib.sha256(document.tenant_id.encode()).hexdigest()[:24]
        taxpayer_partition = hashlib.sha256(document.taxpayer_id.encode()).hexdigest()[:24]
        expected_key = (Path(tenant_partition) / taxpayer_partition / document.sha256[:2]
                        / f"{document.sha256}.pdf").as_posix()
        if document.evidence_id != expected_id or document.storage_key != expected_key:
            raise PermissionError("evidence identity or storage partition does not match its scope")
        candidate = (self.root / document.storage_key).resolve()
        if not candidate.is_relative_to(self.root) or candidate.suffix.lower() != ".pdf":
            raise ValueError("evidence storage key is outside the configured vault")
        content = candidate.read_bytes()
        if len(content) != document.size_bytes or hashlib.sha256(content).hexdigest() != document.sha256:
            raise ValueError("stored taxpayer evidence failed integrity validation")
        return content


def parse_source_decimal(text: str) -> Decimal:
    """Parse a source-rendered monetary number without guessing locale or rounding."""
    value = text.strip().replace("$", "").replace(",", "")
    negative = value.startswith("(") and value.endswith(")")
    if negative:
        value = value[1:-1].strip()
    try:
        parsed = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("source value is not a valid decimal amount") from exc
    if not parsed.is_finite():
        raise ValueError("source value must be finite")
    return -parsed if negative else parsed


class EvidenceWorkspace:
    """Tenant-scoped evidence and candidate registry with append-only review events."""

    def __init__(self) -> None:
        self._documents: dict[str, EvidenceDocument] = {}
        self._pages: dict[tuple[str, int], EvidencePage] = {}
        self._candidates: dict[str, FactCandidate] = {}
        self._reviews: list[FactReviewEvent] = []

    def register_document(self, document: EvidenceDocument, pages: tuple[EvidencePage, ...]) -> None:
        _safe_identity(document.tenant_id, "tenant_id")
        _safe_identity(document.taxpayer_id, "taxpayer_id")
        existing = self._documents.get(document.evidence_id)
        if existing is not None and existing != document:
            raise ValueError("evidence identity already exists with different metadata")
        if not pages or any(page.evidence_id != document.evidence_id for page in pages):
            raise ValueError("all extracted pages must belong to the registered evidence document")
        if {page.page_number for page in pages} != set(range(1, len(pages) + 1)):
            raise ValueError("evidence pages must be contiguous and 1-based")
        self._documents[document.evidence_id] = document
        for page in pages:
            key = (page.evidence_id, page.page_number)
            prior = self._pages.get(key)
            if prior is not None and prior != page:
                raise ValueError("immutable evidence page content cannot be overwritten")
            self._pages[key] = page

    def submit_candidate(self, candidate: FactCandidate) -> tuple[FactCandidate, tuple[FactConflict, ...]]:
        document = self._documents.get(candidate.locator.evidence_id)
        if document is None:
            raise KeyError("candidate references unknown evidence")
        if (document.tenant_id, document.taxpayer_id, document.tax_year) != (
            candidate.tenant_id, candidate.taxpayer_id, candidate.tax_year
        ):
            raise PermissionError("candidate scope does not match its evidence document")
        page = self._pages.get((candidate.locator.evidence_id, candidate.locator.page_number))
        if page is None:
            raise ValueError("candidate references an unknown evidence page")
        if candidate.locator.quote not in page.text:
            raise ValueError("evidence quote is not present verbatim on the referenced page")
        if parse_source_decimal(candidate.locator.source_value_text) != candidate.value:
            raise ValueError("normalized candidate value does not match the cited source value")
        existing = self._candidates.get(candidate.candidate_id)
        if existing is not None:
            if existing != candidate:
                raise ValueError("candidate identity already exists with different content")
            return existing, self.conflicts_for(candidate.candidate_id)
        self._candidates[candidate.candidate_id] = candidate
        return candidate, self.conflicts_for(candidate.candidate_id)

    def conflicts_for(self, candidate_id: str) -> tuple[FactConflict, ...]:
        candidate = self._candidates.get(candidate_id)
        if candidate is None:
            raise KeyError(candidate_id)
        related = [
            item for item in self._candidates.values()
            if (item.tenant_id, item.taxpayer_id, item.tax_year, item.concept_id,
                item.unit, item.source_key) ==
               (candidate.tenant_id, candidate.taxpayer_id, candidate.tax_year,
                candidate.concept_id, candidate.unit, candidate.source_key)
            and self.current_status(item.candidate_id) is not FactCandidateStatus.REJECTED
        ]
        values = tuple(sorted({item.value for item in related}))
        if len(values) <= 1:
            return ()
        return (FactConflict(
            tenant_id=candidate.tenant_id, taxpayer_id=candidate.taxpayer_id,
            tax_year=candidate.tax_year, concept_id=candidate.concept_id, unit=candidate.unit,
            source_key=candidate.source_key, candidate_ids=tuple(sorted(item.candidate_id for item in related)), values=values,
        ),)

    def review_candidate(
        self, event: FactReviewEvent, tenant_id: str, taxpayer_id: str
    ) -> FactCandidateStatus:
        candidate = self._candidates.get(event.candidate_id)
        if candidate is None:
            raise KeyError(event.candidate_id)
        if (candidate.tenant_id, candidate.taxpayer_id) != (
            _safe_identity(tenant_id, "tenant_id"), _safe_identity(taxpayer_id, "taxpayer_id")
        ):
            raise PermissionError("candidate belongs to a different tenant or taxpayer")
        if any(item.event_id == event.event_id for item in self._reviews):
            raise ValueError("review event IDs must be unique")
        if self.current_status(event.candidate_id) is not FactCandidateStatus.PENDING:
            raise ValueError("candidate has already received a terminal review decision")
        if event.decision is ReviewDecision.APPROVE and self.conflicts_for(event.candidate_id):
            raise ValueError("conflicting fact candidates must be reconciled before approval")
        previous = [item.recorded_at for item in self._reviews if item.candidate_id == event.candidate_id]
        if previous and event.recorded_at < max(previous):
            raise ValueError("review events must be append-only and non-decreasing")
        self._reviews.append(event)
        return self.current_status(event.candidate_id)

    def current_status(self, candidate_id: str) -> FactCandidateStatus:
        if candidate_id not in self._candidates:
            raise KeyError(candidate_id)
        events = [item for item in self._reviews if item.candidate_id == candidate_id]
        if not events:
            return FactCandidateStatus.PENDING
        latest = events[-1]
        return (FactCandidateStatus.APPROVED if latest.decision is ReviewDecision.APPROVE
                else FactCandidateStatus.REJECTED)

    def candidates_for_taxpayer(
        self, tenant_id: str, taxpayer_id: str, tax_year: int
    ) -> tuple[FactCandidate, ...]:
        tenant = _safe_identity(tenant_id, "tenant_id")
        taxpayer = _safe_identity(taxpayer_id, "taxpayer_id")
        return tuple(sorted(
            (item for item in self._candidates.values()
             if item.tenant_id == tenant and item.taxpayer_id == taxpayer and item.tax_year == tax_year),
            key=lambda item: (item.concept_id, item.candidate_id),
        ))

    def review_events(self, candidate_id: str) -> tuple[FactReviewEvent, ...]:
        if candidate_id not in self._candidates:
            raise KeyError(candidate_id)
        return tuple(item for item in self._reviews if item.candidate_id == candidate_id)
