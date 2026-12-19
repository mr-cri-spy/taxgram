"""Extracted Schedule 8812 (Form 1040) 2025 field catalog.

Source: IRS Schedule 8812 (2025), https://www.irs.gov/pub/irs-prior/f1040s8--2025.pdf.
Fields and printed arithmetic remain extracted candidates, not reviewed eligibility/tax rules.
"""
from __future__ import annotations

from .forms import CatalogStatus, FieldDataType, FormCatalog, FormFieldDefinition

SCHEDULE8812_SOURCE_ID = "irs:schedule-8812:2025:v1"
SCHEDULE8812_URL = "https://www.irs.gov/pub/irs-prior/f1040s8--2025.pdf"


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
        field_id=f"schedule8812:2025:line:{line}",
        form_id="1040-S8812",
        tax_year=2025,
        line_code=line,
        label=label,
        page=page,
        data_type=data_type,
        source_id=SCHEDULE8812_SOURCE_ID,
        external_references=external,
        dependencies=dependencies,
        operation=operation,
        status=CatalogStatus.EXTRACTED,
    )


_FIELDS = (
    _field("1", "Modified adjusted gross income from Form 1040 line 11a", 1, external=("Form 1040, line 11a",)),
    _field("2a", "Foreign earned income exclusion", 1, external=("Form 2555",)),
    _field("2b", "Foreign housing exclusion or deduction", 1, external=("Form 2555",)),
    _field("2c", "Income excluded from Puerto Rico", 1),
    _field("2d", "Other specified modified AGI adjustments", 1),
    _field("3", "Add lines 1 and 2a through 2d", 1, dependencies=("1", "2a", "2b", "2c", "2d"), operation="sum"),
    _field("4", "Number of qualifying children under age 17 with required SSN", 1, FieldDataType.NUMBER),
    _field("5", "Multiply line 4 by $2,200", 1, dependencies=("4",), operation="multiply_2200"),
    _field("6", "Number of other dependents", 1, FieldDataType.NUMBER),
    _field("7", "Multiply line 6 by $500", 1, dependencies=("6",), operation="multiply_500"),
    _field("8", "Add lines 5 and 7", 1, dependencies=("5", "7"), operation="sum"),
    _field("9", "Applicable modified AGI threshold based on filing status", 1, external=("Schedule 8812 instructions",)),
    _field("10", "Divide line 3 less line 9 by $1,000; increase any fraction to the next whole number", 1, dependencies=("3", "9"), operation="ceiling_divide_1000_floor_zero"),
    _field("11", "Multiply line 10 by 5%", 1, dependencies=("10",), operation="multiply_0_05"),
    _field("12.eligible", "Line 8 is greater than line 11", 1, FieldDataType.BOOLEAN),
    _field("12.amount", "Subtract line 11 from line 8; floor at zero", 1, dependencies=("8", "11"), operation="subtract_floor_zero"),
    _field("13", "Credit limit from Credit Limit Worksheet A", 1, external=("Credit Limit Worksheet A",)),
    _field("14", "Smaller of line 12 amount or line 13; child tax credit and credit for other dependents", 1, dependencies=("12.amount", "13"), operation="minimum", external=("Form 1040, line 19",)),
    _field("15", "Reserved for future use", 2, FieldDataType.TEXT),
    _field("16a", "Subtract line 14 from line 12 amount", 2, dependencies=("12.amount", "14"), operation="subtract_floor_zero"),
    _field("16b", "Number of qualifying children under age 17 multiplied by $1,700", 2, dependencies=("4",), operation="multiply_1700"),
    _field("17", "Smaller of line 16a or line 16b", 2, dependencies=("16a", "16b"), operation="minimum"),
    _field("18a", "Earned income", 2, external=("Earned Income Worksheet",)),
    _field("18b", "Nontaxable combat pay election amount", 2),
    _field("19", "Subtract $2,500 from line 18a; if zero or less enter zero", 2, dependencies=("18a",), operation="subtract_2500_floor_zero"),
    _field("20", "Multiply line 19 by 15%", 2, dependencies=("19",), operation="multiply_0_15"),
    _field("21", "Social security, Medicare, and Additional Medicare Tax withheld", 2, external=("Forms W-2 and 8959",)),
    _field("22", "Additional specified payroll taxes from Schedule 1 and Schedule 2", 2, external=("Schedule 1 line 15; Schedule 2 lines 5, 6 and 13",)),
    _field("23", "Add lines 21 and 22", 2, dependencies=("21", "22"), operation="sum"),
    _field("24", "Additional child tax credit amount from Form 1040 line 27a and Schedule 3 line 11", 2, external=("Form 1040 line 27a; Schedule 3 line 11",)),
    _field("25", "Subtract line 24 from line 23; floor at zero", 2, dependencies=("23", "24"), operation="subtract_floor_zero"),
    _field("26", "Enter the larger of line 20 or line 25", 2, dependencies=("20", "25"), operation="maximum"),
    _field("27", "Smaller of line 17 or line 26; additional child tax credit", 2, dependencies=("17", "26"), operation="minimum", external=("Form 1040, line 28",)),
)

SCHEDULE8812_2025 = FormCatalog("1040-S8812", 2025, SCHEDULE8812_SOURCE_ID, SCHEDULE8812_URL, _FIELDS)

if errors := SCHEDULE8812_2025.validate():
    raise ValueError(f"invalid extracted Schedule 8812 catalog: {errors}")
