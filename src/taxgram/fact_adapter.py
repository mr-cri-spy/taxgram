"""Fail-closed adapter from reviewed evidence candidates to verified graph facts."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import StrEnum

from .evidence import FactCandidate, FactCandidateStatus
from .evidence_persistence import SQLAlchemyEvidenceRepository
from .models import FactStatus, FactValue


class FactMaterializationStatus(StrEnum):
    MATERIALIZED = "materialized"
    NOT_FOUND = "not_found"
    BLOCKED_UNAPPROVED = "blocked_unapproved"
    BLOCKED_REJECTED = "blocked_rejected"
    BLOCKED_REVIEW = "blocked_review"
    BLOCKED_CONFLICT = "blocked_conflict"
    BLOCKED_MULTIPLE_SOURCE_KEYS = "blocked_multiple_source_keys"


@dataclass(frozen=True, slots=True)
class FactMaterializationResult:
    status: FactMaterializationStatus
    fact: FactValue | None
    candidate_ids: tuple[str, ...]
    explanation: str


class ApprovedEvidenceFactAdapter:
    """Materialize only a complete, reviewed, conflict-free single-source fact.

    Distinct source keys (for example multiple W-2 employers) are intentionally
    not summed here. They require a reviewed aggregation specification first.
    """

    def __init__(self, repository: SQLAlchemyEvidenceRepository) -> None:
        self.repository = repository

    def materialize(
        self,
        candidate_id: str,
        tenant_id: str,
        taxpayer_id: str,
        tax_year: int,
    ) -> FactMaterializationResult:
        candidates = self.repository.candidates_for_taxpayer(tenant_id, taxpayer_id, tax_year)
        selected = next((item for item in candidates if item.candidate_id == candidate_id), None)
        if selected is None:
            return self._blocked(
                FactMaterializationStatus.NOT_FOUND, (), "Candidate was not found in this taxpayer scope."
            )

        selected_status = self.repository.current_status(candidate_id, tenant_id, taxpayer_id)
        if selected_status is FactCandidateStatus.REJECTED:
            return self._blocked(
                FactMaterializationStatus.BLOCKED_REJECTED, (candidate_id,),
                "Rejected evidence candidates cannot become verified facts.",
            )
        if selected_status is not FactCandidateStatus.APPROVED:
            return self._blocked(
                FactMaterializationStatus.BLOCKED_UNAPPROVED, (candidate_id,),
                "Candidate has not received an explicit approval decision.",
            )

        related = tuple(
            item for item in candidates
            if (item.concept_id, item.unit, item.tax_year) ==
               (selected.concept_id, selected.unit, selected.tax_year)
            and self.repository.current_status(item.candidate_id, tenant_id, taxpayer_id)
            is not FactCandidateStatus.REJECTED
        )
        related_ids = tuple(sorted(item.candidate_id for item in related))
        if any(
            self.repository.current_status(item.candidate_id, tenant_id, taxpayer_id)
            is not FactCandidateStatus.APPROVED
            for item in related
        ):
            return self._blocked(
                FactMaterializationStatus.BLOCKED_REVIEW, related_ids,
                "Every candidate for this fact must be reviewed before materialization.",
            )

        if len({item.source_key for item in related}) > 1:
            return self._blocked(
                FactMaterializationStatus.BLOCKED_MULTIPLE_SOURCE_KEYS, related_ids,
                "Multiple source components require an explicit reviewed aggregation rule; no automatic sum was applied.",
            )

        conflicts = self.repository.conflicts_for(candidate_id, tenant_id, taxpayer_id)
        if conflicts:
            return self._blocked(
                FactMaterializationStatus.BLOCKED_CONFLICT, related_ids,
                "Conflicting source values remain unresolved.",
            )

        values = {item.value for item in related}
        if len(values) != 1:
            return self._blocked(
                FactMaterializationStatus.BLOCKED_CONFLICT, related_ids,
                "Approved duplicate evidence does not agree on one value.",
            )

        value = next(iter(values))
        evidence_ids = tuple(sorted({item.locator.evidence_id for item in related}))
        fact_id = "evidence-fact:" + hashlib.sha256(
            "|".join(related_ids).encode()
        ).hexdigest()
        confidences = [item.confidence for item in related]
        confidence = min(confidences) if all(item is not None for item in confidences) else None
        fact = FactValue(
            fact_id=fact_id,
            concept_id=selected.concept_id,
            value=value,
            tax_year=tax_year,
            status=FactStatus.VERIFIED,
            evidence_ids=evidence_ids,
            unit=selected.unit,
            confidence=confidence,
        )
        return FactMaterializationResult(
            FactMaterializationStatus.MATERIALIZED,
            fact,
            related_ids,
            "Materialized from approved, source-grounded evidence with no unresolved conflicts.",
        )

    @staticmethod
    def _blocked(
        status: FactMaterializationStatus, candidate_ids: tuple[str, ...], explanation: str
    ) -> FactMaterializationResult:
        return FactMaterializationResult(status, None, candidate_ids, explanation)
