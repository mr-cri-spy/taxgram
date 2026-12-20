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
class TaxTableRow:
    """One official tax-table interval, scoped to a tax year and filing status."""

    row_id: str
    tax_year: int
    filing_status: str
    lower_bound: Decimal
    upper_bound: Decimal
    tax: Decimal
    source_id: str

    def __post_init__(self) -> None:
        if not all(value.strip() for value in (self.row_id, self.filing_status, self.source_id)):
            raise ValueError(
                "tax table row identity, filing status and source ID must not be blank"
            )
        if not 1900 <= self.tax_year <= 2200:
            raise ValueError("invalid tax table year")
        if self.lower_bound < 0 or self.upper_bound <= self.lower_bound or self.tax < 0:
            raise ValueError("invalid tax table interval or amount")


@dataclass(frozen=True, slots=True)
class CalculationSpec:
    calculation_id: str
    tax_year: int
    operation: str
    input_concepts: tuple[str, ...]
    output_concept: str
    rounding_places: int = 0
    filing_status: str | None = None
    tax_table_rows: tuple[TaxTableRow, ...] = ()


@dataclass(frozen=True, slots=True)
class CalculationResult:
    calculation_id: str
    tax_year: int
    status: CalculationStatus
    value: Decimal | None
    inputs: tuple[str, ...]
    explanation: str
    lookup_row_id: str | None = None


class DeterministicCalculationEngine:
    """Small allow-listed execution runtime; expand only with reviewed specifications."""

    def execute(self, spec: CalculationSpec, facts: Mapping[str, FactValue]) -> CalculationResult:
        selected: list[FactValue] = []
        for concept in spec.input_concepts:
            fact = facts.get(concept)
            if fact is None or fact.status is FactStatus.MISSING:
                return self._blocked(
                    spec, CalculationStatus.BLOCKED_MISSING_INPUT, f"Missing input: {concept}"
                )
            if fact.status is FactStatus.UNKNOWN:
                return self._blocked(
                    spec, CalculationStatus.BLOCKED_UNKNOWN_INPUT, f"Unknown input: {concept}"
                )
            if fact.status is FactStatus.CONFLICTING:
                return self._blocked(
                    spec, CalculationStatus.BLOCKED_CONFLICT, f"Conflicting input: {concept}"
                )
            if fact.status is FactStatus.NOT_APPLICABLE:
                return self._blocked(
                    spec, CalculationStatus.BLOCKED_UNKNOWN_INPUT,
                    f"Applicability not resolved: {concept}",
                )
            if fact.status is not FactStatus.VERIFIED:
                return self._blocked(
                    spec, CalculationStatus.BLOCKED_UNVERIFIED_INPUT,
                    f"Input is not verified: {concept}",
                )
            if fact.tax_year != spec.tax_year:
                return self._blocked(
                    spec, CalculationStatus.UNSUPPORTED, f"Tax-year mismatch for {concept}"
                )
            assert fact.value is not None
            selected.append(fact)

        lookup_row: TaxTableRow | None = None
        if spec.operation == "sum":
            raw = sum((fact.value for fact in selected if fact.value is not None), Decimal("0"))
        elif spec.operation == "subtract" and len(selected) == 2:
            raw = selected[0].value - selected[1].value  # type: ignore[operator]
        elif spec.operation == "subtract_floor_zero" and len(selected) == 2:
            raw = max(
                Decimal("0"),
                selected[0].value - selected[1].value,  # type: ignore[operator]
            )
        elif spec.operation == "copy" and len(selected) == 1:
            raw = selected[0].value  # type: ignore[assignment]
        elif spec.operation == "positive_difference" and len(selected) == 2:
            raw = max(
                Decimal("0"),
                selected[0].value - selected[1].value,  # type: ignore[operator]
            )
        elif spec.operation == "tax_table_lookup" and len(selected) == 1:
            if not spec.filing_status or not spec.tax_table_rows:
                return self._blocked(
                    spec, CalculationStatus.UNSUPPORTED,
                    "Tax-table lookup requires a filing status and source-backed rows.",
                )
            taxable_income = selected[0].value
            assert taxable_income is not None
            matches = [
                row for row in spec.tax_table_rows
                if row.tax_year == spec.tax_year
                and row.filing_status == spec.filing_status
                and row.lower_bound <= taxable_income < row.upper_bound
            ]
            if len(matches) != 1:
                return self._blocked(
                    spec, CalculationStatus.UNSUPPORTED,
                    (
                        "No unique tax-table row matches the tax year, filing status "
                        "and taxable income."
                    ),
                )
            lookup_row = matches[0]
            raw = lookup_row.tax
        else:
            return self._blocked(
                spec, CalculationStatus.UNSUPPORTED, f"Unsupported operation: {spec.operation}"
            )

        quantum = Decimal("1").scaleb(-spec.rounding_places)
        value = raw.quantize(quantum, rounding=ROUND_HALF_UP)
        explanation = f"Executed allow-listed {spec.operation} using {len(selected)} input facts."
        if lookup_row is not None:
            explanation = (
                f"Matched official tax-table row {lookup_row.row_id} for "
                f"{lookup_row.filing_status}, tax year {lookup_row.tax_year}."
            )
        return CalculationResult(
            spec.calculation_id, spec.tax_year, CalculationStatus.COMPLETE,
            value, tuple(f.fact_id for f in selected), explanation,
            lookup_row.row_id if lookup_row is not None else None,
        )

    @staticmethod
    def _blocked(
        spec: CalculationSpec, status: CalculationStatus, reason: str
    ) -> CalculationResult:
        return CalculationResult(spec.calculation_id, spec.tax_year, status, None, (), reason)
