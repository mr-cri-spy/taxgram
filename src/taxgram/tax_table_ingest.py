"""Strict parser for the row-oriented IRS individual income tax table extraction.

The parser deliberately fails closed: it accepts only complete six-column row records,
requires contiguous $50 intervals, and validates full $0–$100,000 coverage before
returning executable TaxTableRow objects. It does not itself approve the source artifact.
"""
from __future__ import annotations

import hashlib
import re
from decimal import Decimal
from typing import Sequence

from .calculations import TaxTableRow

_ROW_PATTERN = re.compile(
    r"^\\s*([\\d,]+)\\s+([\\d,]+)\\s+([\\d,]+)\\s+([\\d,]+)\\s+([\\d,]+)\\s+([\\d,]+)\\s*$"
)
_FILING_STATUSES = (
    "single",
    "married_filing_jointly",
    "married_filing_separately",
    "head_of_household",
)


class TaxTableExtractionError(ValueError):
    """Raised when extracted IRS tax-table text is incomplete or ambiguous."""


def parse_irs_tax_table_pages(
    page_texts: Sequence[str],
    *,
    tax_year: int,
    source_id: str,
    expected_start: Decimal = Decimal("0"),
    expected_end: Decimal = Decimal("100000"),
    interval_width: Decimal = Decimal("50"),
) -> tuple[TaxTableRow, ...]:
    """Parse row-oriented IRS table text into four filing-status row series.

    Input page text must preserve each table row as one line:
    lower upper single mfj mfs hoh. Header/footer/sample lines are ignored.
    """
    if not 1900 <= tax_year <= 2200:
        raise TaxTableExtractionError("invalid tax year")
    if not source_id.strip():
        raise TaxTableExtractionError("source_id must not be blank")
    if not page_texts:
        raise TaxTableExtractionError("no tax-table pages were supplied")
    if interval_width <= 0 or expected_end <= expected_start:
        raise TaxTableExtractionError("invalid expected tax-table coverage")

    parsed: dict[Decimal, tuple[Decimal, tuple[Decimal, ...]]] = {}
    for page_number, page_text in enumerate(page_texts, start=1):
        for line_number, line in enumerate(page_text.splitlines(), start=1):
            match = _ROW_PATTERN.fullmatch(line)
            if match is None:
                continue
            numbers = tuple(
                Decimal(value.replace(",", "")) for value in match.groups()
            )
            lower, upper, *tax_values = numbers
            if upper - lower != interval_width:
                raise TaxTableExtractionError(
                    f"invalid interval on extracted page {page_number}, line {line_number}"
                )
            if lower < expected_start or upper > expected_end:
                raise TaxTableExtractionError(
                    f"row outside expected coverage on page {page_number}, line {line_number}"
                )
            if any(value < 0 for value in tax_values):
                raise TaxTableExtractionError("tax table amounts cannot be negative")
            if lower in parsed:
                raise TaxTableExtractionError(f"duplicate tax table interval starting at {lower}")
            parsed[lower] = (upper, tuple(tax_values))

    expected_count = int((expected_end - expected_start) / interval_width)
    if Decimal(expected_count) * interval_width != expected_end - expected_start:
        raise TaxTableExtractionError("expected coverage is not divisible by interval width")
    if len(parsed) != expected_count:
        raise TaxTableExtractionError(
            f"incomplete tax table: expected {expected_count} intervals, found {len(parsed)}"
        )

    for status_index, filing_status in enumerate(_FILING_STATUSES):
        prior_tax: Decimal | None = None
        for index in range(expected_count):
            lower = expected_start + interval_width * index
            current_tax = parsed[lower][1][status_index]
            if prior_tax is not None and current_tax < prior_tax:
                raise TaxTableExtractionError(
                    f"tax amounts decrease for {filing_status} at interval {lower}"
                )
            prior_tax = current_tax

    rows: list[TaxTableRow] = []
    for index in range(expected_count):
        lower = expected_start + interval_width * index
        record = parsed.get(lower)
        if record is None:
            raise TaxTableExtractionError(f"missing tax table interval starting at {lower}")
        upper, taxes = record
        expected_upper = lower + interval_width
        if upper != expected_upper:
            raise TaxTableExtractionError(f"non-contiguous tax table interval at {lower}")
        for filing_status, tax in zip(_FILING_STATUSES, taxes, strict=True):
            stable_id = hashlib.sha256(
                f"{source_id}:{tax_year}:{filing_status}:{lower}:{upper}:{tax}".encode()
            ).hexdigest()[:20]
            rows.append(TaxTableRow(
                row_id=f"irs-tax-table:{tax_year}:{stable_id}",
                tax_year=tax_year,
                filing_status=filing_status,
                lower_bound=lower,
                upper_bound=upper,
                tax=tax,
                source_id=source_id,
            ))
    return tuple(rows)
