"""Extracted Schedule A (Form 1040) 2025 field catalog.

Source: IRS Schedule A (2025), https://www.irs.gov/pub/irs-prior/f1040sa--2025.pdf.
The field inventory and printed arithmetic remain extracted candidates, not reviewed tax rules.
"""
from __future__ import annotations

from .forms import CatalogStatus, FieldDataType, FormCatalog, FormFieldDefinition

SCHEDULEA_SOURCE_ID = "irs:schedule-a:2025:v1"
SCHEDULEA_URL = "https://www.irs.gov/pub/irs-prior/f1040sa--2025.pdf"


def _field(
    line: str,
    label: str,
    data_type: FieldDataType = FieldDataType.MONEY,
    *,
    dependencies: tuple[str, ...] = (),
    operation: str | None = None,
    external: tuple[str, ...] = (),
) -> FormFieldDefinition:
    return FormFieldDefinition(
        field_id=f"schedulea:2025:line:{line}",
        form_id="1040-SA",
        tax_year=2025,
        line_code=line,
        label=label,
        page=1,
        data_type=data_type,
        source_id=SCHEDULEA_SOURCE_ID,
        external_references=external,
        dependencies=dependencies,
        operation=operation,
        status=CatalogStatus.EXTRACTED,
    )


_FIELDS = (
    _field("1", "Medical and dental expenses"),
    _field("2", "Adjusted gross income from Form 1040 line 11b", external=("Form 1040, line 11b",)),
    _field("3", "7.5% of adjusted gross income", dependencies=("2",), operation="multiply_0_075"),
    _field("4", "Medical and dental deduction; subtract line 3 from line 1, floor at zero", dependencies=("1", "3"), operation="subtract_floor_zero"),
    _field("5a", "State and local income taxes or general sales taxes"),
    _field("5a.sales_tax_election", "Election to include general sales taxes instead of income taxes", FieldDataType.BOOLEAN),
    _field("5b", "State and local real estate taxes"),
    _field("5c", "State and local personal property taxes"),
    _field("5d", "Total state and local taxes; add lines 5a through 5c", dependencies=("5a", "5b", "5c"), operation="sum"),
    _field("5e", "Deductible state and local taxes after the $40,000 ($20,000 MFS) cap and applicable income phaseout", dependencies=("5d", "2"), operation="salt_cap_and_phaseout"),
    _field("6.description", "Other taxes description", FieldDataType.TEXT),
    _field("6.amount", "Other taxes amount"),
    _field("7", "Total taxes paid; add lines 5e and 6", dependencies=("5e", "6.amount"), operation="sum"),
    _field("8.home_loan_other_use", "Home mortgage loan proceeds were used for purposes other than buying, building, or improving the home", FieldDataType.BOOLEAN),
    _field("8a", "Home mortgage interest and points reported on Form 1098"),
    _field("8b", "Home mortgage interest not reported on Form 1098"),
    _field("8c", "Points not reported on Form 1098"),
    _field("8d", "Reserved for future use", FieldDataType.TEXT),
    _field("8e", "Total home mortgage interest and points; add lines 8a through 8c", dependencies=("8a", "8b", "8c"), operation="sum"),
    _field("9", "Investment interest", external=("Form 4952, if required",)),
    _field("10", "Total interest paid; add lines 8e and 9", dependencies=("8e", "9"), operation="sum"),
    _field("11", "Gifts by cash or check"),
    _field("12", "Gifts other than by cash or check", external=("Form 8283, if required",)),
    _field("13", "Charitable contribution carryover from prior year"),
    _field("14", "Total gifts to charity; add lines 11 through 13", dependencies=("11", "12", "13"), operation="sum"),
    _field("15", "Casualty and theft losses from a federally declared disaster", external=("Form 4684, line 18",)),
    _field("16.description", "Other itemized deductions description", FieldDataType.TEXT),
    _field("16.amount", "Other itemized deductions amount"),
    _field("17", "Total itemized deductions; add amounts for lines 4 through 16 and report on Form 1040 line 12e", dependencies=("4", "7", "10", "14", "15", "16.amount"), operation="sum"),
    _field("18", "Election to itemize deductions even when less than the standard deduction", FieldDataType.BOOLEAN),
)

SCHEDULEA_2025 = FormCatalog("1040-SA", 2025, SCHEDULEA_SOURCE_ID, SCHEDULEA_URL, _FIELDS)

if errors := SCHEDULEA_2025.validate():
    raise ValueError(f"invalid extracted Schedule A catalog: {errors}")
