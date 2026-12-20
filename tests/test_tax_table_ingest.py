from decimal import Decimal

import pytest

from taxgram.tax_table_ingest import (
    TaxTableExtractionError,
    parse_irs_tax_table_pages,
)


def _complete_rows() -> list[str]:
    lines = []
    for index in range(2000):
        lower = index * 50
        upper = lower + 50
        single = max(0, index * 6 - 235)
        married_joint = max(0, single - 239)
        married_separate = single
        head_of_household = max(0, single - 102)
        lines.append(
            f"{lower:,} {upper:,} {single:,} {married_joint:,} "
            f"{married_separate:,} {head_of_household:,}"
        )
    return lines


def test_parser_returns_complete_tax_year_and_filing_status_coverage() -> None:
    lines = _complete_rows()
    rows = parse_irs_tax_table_pages(
        ["\n".join(lines[:1000]), "\n".join(lines[1000:])],
        tax_year=2025,
        source_id="irs:form1040-instructions:2025:v1",
    )

    assert len(rows) == 8000
    assert len({row.row_id for row in rows}) == 8000
    alex_row = [
        row for row in rows
        if row.filing_status == "single"
        and row.lower_bound == Decimal("42750")
    ]
    assert len(alex_row) == 1
    assert alex_row[0].upper_bound == Decimal("42800")
    assert alex_row[0].tax == Decimal("4895")
    other_status_rows = {
        row.filing_status: row.tax
        for row in rows
        if row.lower_bound == Decimal("42750")
    }
    assert other_status_rows == {
        "single": Decimal("4895"),
        "married_filing_jointly": Decimal("4656"),
        "married_filing_separately": Decimal("4895"),
        "head_of_household": Decimal("4793"),
    }
    assert alex_row[0].source_id == "irs:form1040-instructions:2025:v1"


def test_parser_fails_closed_when_an_interval_is_missing() -> None:
    lines = _complete_rows()
    del lines[855]

    with pytest.raises(TaxTableExtractionError, match="incomplete tax table"):
        parse_irs_tax_table_pages(
            ["\n".join(lines)],
            tax_year=2025,
            source_id="irs:form1040-instructions:2025:v1",
        )


def test_parser_rejects_duplicate_intervals() -> None:
    lines = _complete_rows()
    lines.append(lines[855])

    with pytest.raises(TaxTableExtractionError, match="duplicate tax table interval"):
        parse_irs_tax_table_pages(
            ["\n".join(lines)],
            tax_year=2025,
            source_id="irs:form1040-instructions:2025:v1",
        )


def test_parser_rejects_non_monotonic_tax_amounts() -> None:
    lines = _complete_rows()
    values = lines[856].split()
    values[2] = "1"
    lines[856] = " ".join(values)

    with pytest.raises(TaxTableExtractionError, match="tax amounts decrease"):
        parse_irs_tax_table_pages(
            ["\n".join(lines)],
            tax_year=2025,
            source_id="irs:form1040-instructions:2025:v1",
        )
