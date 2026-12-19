"""Core, dependency-light domain models for TaxGram."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any
from urllib.parse import urlparse


class VerificationStatus(StrEnum):
    DISCOVERED = "discovered"
    EXTRACTED = "extracted"
    SOURCE_VERIFIED = "source_verified"
    REVIEWED = "reviewed"
    REJECTED = "rejected"
    UNAVAILABLE = "unavailable"


class FactStatus(StrEnum):
    VERIFIED = "verified"
    UNVERIFIED = "unverified"
    INFERRED = "inferred"
    MISSING = "missing"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"
    CONFLICTING = "conflicting"


@dataclass(frozen=True, slots=True)
class SourceRecord:
    source_id: str
    title: str
    uri: str
    category: str
    tax_years: tuple[int, ...] = ()
    publication_date: date | None = None
    revision_date: date | None = None
    retrieved_at: datetime | None = None
    content_sha256: str | None = None
    extraction_status: str = "not_started"
    verification_status: VerificationStatus = VerificationStatus.DISCOVERED
    superseded_by: str | None = None

    def __post_init__(self) -> None:
        for name in ("source_id", "title", "category"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} must not be blank")
        parsed = urlparse(self.uri)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("IRS source URI must be an absolute HTTPS URL")
        if any(year < 1900 or year > 2200 for year in self.tax_years):
            raise ValueError("tax_years contains an invalid year")
        if self.retrieved_at and self.retrieved_at.tzinfo is None:
            raise ValueError("retrieved_at must be timezone-aware")
        if self.content_sha256 and not re.fullmatch(r"[a-fA-F0-9]{64}", self.content_sha256):
            raise ValueError("content_sha256 must be a 64-character SHA-256 hex digest")


@dataclass(frozen=True, slots=True)
class TaxNode:
    node_id: str
    kind: str
    label: str
    tax_year: int | None = None
    source_ids: tuple[str, ...] = ()
    attributes: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.node_id.strip() or not self.kind.strip() or not self.label.strip():
            raise ValueError("node_id, kind and label must not be blank")
        if self.tax_year is not None and not 1900 <= self.tax_year <= 2200:
            raise ValueError("invalid tax year")


@dataclass(frozen=True, slots=True)
class TaxEdge:
    edge_id: str
    source: str
    target: str
    relationship: str
    tax_year: int | None = None
    source_ids: tuple[str, ...] = ()
    confidence: Decimal = Decimal("1")
    verification_status: VerificationStatus = VerificationStatus.DISCOVERED
    valid_from: date | None = None
    valid_to: date | None = None

    def __post_init__(self) -> None:
        if any(not value.strip() for value in (self.edge_id, self.source, self.target, self.relationship)):
            raise ValueError("edge identity and relationship fields must not be blank")
        if not Decimal("0") <= self.confidence <= Decimal("1"):
            raise ValueError("confidence must be between 0 and 1")
        if self.valid_from and self.valid_to and self.valid_to < self.valid_from:
            raise ValueError("valid_to cannot precede valid_from")


@dataclass(frozen=True, slots=True)
class FactValue:
    fact_id: str
    concept_id: str
    value: Decimal | None
    tax_year: int
    status: FactStatus
    evidence_ids: tuple[str, ...] = ()
    unit: str = "USD"
    confidence: Decimal | None = None

    def __post_init__(self) -> None:
        no_value_states = {FactStatus.MISSING, FactStatus.UNKNOWN, FactStatus.NOT_APPLICABLE, FactStatus.CONFLICTING}
        if self.status in no_value_states and self.value is not None:
            raise ValueError(f"{self.status.value} facts must not carry a numeric value")
        if self.status not in no_value_states and self.value is None:
            raise ValueError(f"{self.status.value} facts require an explicit value")
        if self.confidence is not None and not Decimal("0") <= self.confidence <= Decimal("1"):
            raise ValueError("confidence must be between 0 and 1")
