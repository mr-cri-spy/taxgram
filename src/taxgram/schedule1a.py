"""Extracted Schedule 1-A (Form 1040) 2025 field catalog.

Source: IRS Schedule 1-A (2025), https://www.irs.gov/pub/irs-prior/f1040s1a--2025.pdf.
All fields and formulas are extracted candidates, not reviewed tax rules.
"""
from __future__ import annotations

from .forms import CatalogStatus, FieldDataType, FormCatalog, FormFieldDefinition

SCHEDULE1A_SOURCE_ID = "irs:schedule1a:2025:v1"
SCHEDULE1A_URL = "https://www.irs.gov/pub/irs-prior/f1040s1a--2025.pdf"


def _field(
    line: str,
    label: str,
    page: int,
    data_type: FieldDataType = FieldDataType.MONEY,
    *,
    dependencies: tuple[str, ...] = (),
    operation: str | None = None,
    external: tuple[str, ...] = (),
) -> FormFieldDefinition:
    return FormFieldDefinition(
        field_id=f"schedule1a:2025:line:{line}",
        form_id="1040-S1A",
        tax_year=2025,
        line_code=line,
        label=label,
        page=page,
        data_type=data_type,
        source_id=SCHEDULE1A_SOURCE_ID,
        external_references=external,
        dependencies=dependencies,
        operation=operation,
        status=CatalogStatus.EXTRACTED,
    )


_FIELDS = (
    _field("1", "Modified adjusted gross income: Form 1040 line 11b", 1, external=("Form 1040, line 11b",)),
    _field("2a", "Income from Puerto Rico excluded", 1),
    _field("2b", "Amount from Form 2555, line 45", 1, external=("Form 2555, line 45",)),
    _field("2c", "Amount from Form 2555, line 50", 1, external=("Form 2555, line 50",)),
    _field("2d", "Amount from Form 4563, line 15", 1, external=("Form 4563, line 15",)),
    _field("2e", "Add lines 2a, 2b, 2c, and 2d", 1, dependencies=("2a", "2b", "2c", "2d"), operation="sum"),
    _field("3", "Modified adjusted gross income (MAGI)", 1, dependencies=("1", "2e"), operation="sum"),
    _field("4a", "Qualified tips included on Form W-2, box 7", 1, external=("Form W-2, box 7",)),
    _field("4b", "Qualified tips included on Form 4137, line 1, row A, column (c)", 1, external=("Form 4137",)),
    _field("4c", "Qualified tips received as an employee", 1),
    _field("5", "Qualified tips received in the course of a trade or business", 1, external=("Forms 1099-NEC, 1099-MISC, or 1099-K",)),
    _field("6", "Add lines 4c and 5", 1, dependencies=("4c", "5"), operation="sum"),
    _field("7", "Smaller of line 6 or $25,000", 1, dependencies=("6",), operation="min_25000"),
    _field("8", "MAGI from line 3", 1, dependencies=("3",), operation="copy"),
    _field("9", "Threshold: $150,000 ($300,000 if married filing jointly)", 1),
    _field("10", "Subtract line 9 from line 8", 1, dependencies=("8", "9"), operation="subtract"),
    _field("11", "Divide line 10 by $1,000 and round down to whole number", 1, dependencies=("10",), operation="floor_divide_1000"),
    _field("12", "Multiply line 11 by $100", 1, dependencies=("11",), operation="multiply_100"),
    _field("13", "Qualified tips deduction after income phaseout", 1, dependencies=("7", "12"), operation="phaseout_floor_zero"),
    _field("14a", "Qualified overtime compensation included in Form W-2, box 1", 1, external=("Form W-2, box 1",)),
    _field("14b", "Qualified overtime compensation included in Form 1099-NEC or 1099-MISC", 1, external=("Forms 1099-NEC and 1099-MISC",)),
    _field("14c", "Add lines 14a and 14b", 1, dependencies=("14a", "14b"), operation="sum"),
    _field("15", "Smaller of line 14c or $12,500 ($25,000 if married filing jointly)", 1, dependencies=("14c",), operation="min_12500_or_25000_mfj"),
    _field("16", "MAGI from line 3", 1, dependencies=("3",), operation="copy"),
    _field("17", "Threshold: $150,000 ($300,000 if married filing jointly)", 1),
    _field("18", "Subtract line 17 from line 16", 1, dependencies=("16", "17"), operation="subtract"),
    _field("19", "Divide line 18 by $1,000 and round down to whole number", 1, dependencies=("18",), operation="floor_divide_1000"),
    _field("20", "Multiply line 19 by $100", 1, dependencies=("19",), operation="multiply_100"),
    _field("21", "Qualified overtime compensation deduction after income phaseout", 1, dependencies=("15", "20"), operation="phaseout_floor_zero"),
    _field("22a.vin", "Passenger vehicle identification number (vehicle A)", 2, FieldDataType.TEXT),
    _field("22a.prior_deducted_interest", "Vehicle A interest deducted on Schedule C, E, or F", 2),
    _field("22a.qualified_interest", "Vehicle A qualified passenger vehicle loan interest for Schedule 1-A", 2),
    _field("22b.vin", "Passenger vehicle identification number (vehicle B)", 2, FieldDataType.TEXT),
    _field("22b.prior_deducted_interest", "Vehicle B interest deducted on Schedule C, E, or F", 2),
    _field("22b.qualified_interest", "Vehicle B qualified passenger vehicle loan interest for Schedule 1-A", 2),
    _field("23", "Total qualified passenger vehicle loan interest from lines 22a and 22b, column (iii)", 2, dependencies=("22a.qualified_interest", "22b.qualified_interest"), operation="sum"),
    _field("24", "Smaller of line 23 or $10,000", 2, dependencies=("23",), operation="min_10000"),
    _field("25", "MAGI from line 3", 2, dependencies=("3",), operation="copy"),
    _field("26", "Threshold: $100,000 ($200,000 if married filing jointly)", 2),
    _field("27", "Subtract line 26 from line 25", 2, dependencies=("25", "26"), operation="subtract"),
    _field("28", "Divide line 27 by $1,000 and round up to whole number", 2, dependencies=("27",), operation="ceiling_divide_1000"),
    _field("29", "Multiply line 28 by $200", 2, dependencies=("28",), operation="multiply_200"),
    _field("30", "Qualified passenger vehicle loan interest deduction after income phaseout", 2, dependencies=("24", "29"), operation="phaseout_floor_zero"),
    _field("31", "MAGI from line 3", 2, dependencies=("3",), operation="copy"),
    _field("32", "Threshold: $75,000 ($150,000 if married filing jointly)", 2),
    _field("33", "Subtract line 32 from line 31", 2, dependencies=("31", "32"), operation="subtract"),
    _field("34", "Multiply line 33 by 6%", 2, dependencies=("33",), operation="multiply_0_06"),
    _field("35", "Subtract line 34 from $6,000; enter zero if zero or less", 2, dependencies=("34",), operation="subtract_from_6000_floor_zero"),
    _field("36a", "Enhanced senior deduction for taxpayer meeting age and SSN requirements", 2, dependencies=("35",), operation="conditional_copy"),
    _field("36b", "Enhanced senior deduction for spouse meeting age and SSN requirements", 2, dependencies=("35",), operation="conditional_copy"),
    _field("37", "Enhanced deduction for seniors; add lines 36a and 36b", 2, dependencies=("36a", "36b"), operation="sum"),
    _field("38", "Total additional deductions; add lines 13, 21, 30, and 37", 2, dependencies=("13", "21", "30", "37"), operation="sum"),
)

SCHEDULE1A_2025 = FormCatalog("1040-S1A", 2025, SCHEDULE1A_SOURCE_ID, SCHEDULE1A_URL, _FIELDS)

if errors := SCHEDULE1A_2025.validate():
    raise ValueError(f"invalid extracted Schedule 1-A catalog: {errors}")
