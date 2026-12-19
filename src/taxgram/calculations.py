"""Deterministic, Decimal-based calculation primitives. No LLM arithmetic."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from enum import StrEnum
from typing import Mapping

from .models import FactStatus, FactValue


class CalculationStatus(StrEnum):
    COMPLETE = "complete"
    BLOCKED_MISSING_INPUT = "blocked_missing_input"
    BLOCKED_UNKNOWN_INPUT = "blocked_unknown_input"
    BLOCKED_CONFLICT = "blocked_conflict"
    BLOCKED_UNVERIFIED_INPUT = "blocked_unverified_input"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True, slots=True)
class CalculationSpec:
    calculation_id: str
    tax_year: int
    operation: str
    input_concepts: tuple[str, ...]
    output_concept: str
    rounding_places: int = 0


@dataclass(frozen=True, slots=True)
class CalculationResult:
    calculation_id: str
    tax_year: int
    status: CalculationStatus
    value: Decimal | None
    inputs: tuple[str, ...]
    explanation: str


class DeterministicCalculationEngine:
    """Small allow-listed execution runtime; expand only with reviewed specifications."""

    def execute(self, spec: CalculationSpec, facts: Mapping[str, FactValue]) -> CalculationResult:
        selected: list[FactValue] = []
        for concept in spec.input_concepts:
            fact = facts.get(concept)
            if fact is None or fact.status is FactStatus.MISSING:
                return self._blocked(spec, CalculationStatus.BLOCKED_MISSING_INPUT, f"Missing input: {concept}")
            if fact.status is FactStatus.UNKNOWN:
                return self._blocked(spec, CalculationStatus.BLOCKED_UNKNOWN_INPUT, f"Unknown input: {concept}")
            if fact.status is FactStatus.CONFLICTING:
                return self._blocked(spec, CalculationStatus.BLOCKED_CONFLICT, f"Conflicting input: {concept}")
            if fact.status is FactStatus.NOT_APPLICABLE:
                return self._blocked(spec, CalculationStatus.BLOCKED_UNKNOWN_INPUT, f"Applicability not resolved: {concept}")
            if fact.status is not FactStatus.VERIFIED:
                return self._blocked(spec, CalculationStatus.BLOCKED_UNVERIFIED_INPUT, f"Input is not verified: {concept}")
            if fact.tax_year != spec.tax_year:
                return self._blocked(spec, CalculationStatus.UNSUPPORTED, f"Tax-year mismatch for {concept}")
            assert fact.value is not None
            selected.append(fact)

        if spec.operation == "sum":
            raw = sum((fact.value for fact in selected if fact.value is not None), Decimal("0"))
        elif spec.operation == "subtract" and len(selected) == 2:
            raw = selected[0].value - selected[1].value  # type: ignore[operator]
        else:
            return self._blocked(spec, CalculationStatus.UNSUPPORTED, f"Unsupported operation: {spec.operation}")

        quantum = Decimal("1").scaleb(-spec.rounding_places)
        value = raw.quantize(quantum, rounding=ROUND_HALF_UP)
        return CalculationResult(spec.calculation_id, spec.tax_year, CalculationStatus.COMPLETE,
                                 value, tuple(f.fact_id for f in selected),
                                 f"Executed allow-listed {spec.operation} using {len(selected)} input facts.")

    @staticmethod
    def _blocked(spec: CalculationSpec, status: CalculationStatus, reason: str) -> CalculationResult:
        return CalculationResult(spec.calculation_id, spec.tax_year, status, None, (), reason)
