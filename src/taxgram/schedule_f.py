"""Extracted Schedule F (Form 1040) 2025 farm income and expense catalog.

Source: IRS Schedule F (2025), https://www.irs.gov/pub/irs-prior/f1040sf--2025.pdf.
Cash and accrual method sections are preserved separately; this is not a tax calculation approval.
"""
from __future__ import annotations

from .forms import CatalogStatus, FieldDataType, FormCatalog, FormFieldDefinition

SCHEDULEF_SOURCE_ID = "irs:schedule-f:2025:v1"
SCHEDULEF_URL = "https://www.irs.gov/pub/irs-prior/f1040sf--2025.pdf"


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
        field_id=f"schedulef:2025:line:{line}",
        form_id="1040-SF",
        tax_year=2025,
        line_code=line,
        label=label,
        page=page,
        data_type=data_type,
        source_id=SCHEDULEF_SOURCE_ID,
        external_references=external,
        dependencies=dependencies,
        operation=operation,
        status=CatalogStatus.EXTRACTED,
    )


_EXPENSE_LABELS = {
    10: "Car and truck expenses",
    11: "Chemicals",
    12: "Conservation expenses",
    13: "Custom hire (machine work)",
    14: "Depreciation and section 179 expense",
    15: "Employee benefit programs other than line 23",
    16: "Feed",
    17: "Fertilizers and lime",
    18: "Freight and trucking",
    19: "Gasoline, fuel and oil",
    20: "Insurance other than health",
    "21a": "Mortgage interest paid to banks and other financial institutions",
    "21b": "Other interest",
    22: "Labor hired less employment credits",
    23: "Pension and profit-sharing plans",
    "24a": "Rent or lease of vehicles, machinery and equipment",
    "24b": "Rent or lease of other property",
    25: "Repairs and maintenance",
    26: "Seeds and plants",
    27: "Storage and warehousing",
    28: "Supplies",
    29: "Taxes",
    30: "Utilities",
    31: "Veterinary, breeding and medicine",
}

_FIELDS = [
    _field("A", "Principal crop or activity", 1, FieldDataType.TEXT),
    _field("B", "Principal agricultural activity code", 1, FieldDataType.TEXT),
    _field("C", "Accounting method: cash or accrual", 1, FieldDataType.TEXT),
    _field("D", "Employer identification number", 1, FieldDataType.TEXT),
    _field("E", "Materially participated in farm operation during 2025", 1, FieldDataType.BOOLEAN),
    _field("F", "Made payments requiring Forms 1099 during 2025", 1, FieldDataType.BOOLEAN),
    _field("G", "Filed or will file required Forms 1099", 1, FieldDataType.BOOLEAN),
    _field("1a", "Sales of purchased livestock and other resale items", 1),
    _field("1b", "Cost or other basis of purchased livestock or resale items", 1),
    _field("1c", "Subtract line 1b from line 1a", 1, dependencies=("1a", "1b"), operation="subtract"),
    _field("2", "Sales of livestock, produce, grains and other products raised", 1),
    _field("3a", "Cooperative distributions reported on Form 1099-PATR", 1),
    _field("3b", "Taxable amount of cooperative distributions", 1),
    _field("4a", "Agricultural program payments", 1),
    _field("4b", "Taxable amount of agricultural program payments", 1),
    _field("5a", "Commodity Credit Corporation loans reported under election", 1),
    _field("5b", "Commodity Credit Corporation loans forfeited", 1),
    _field("5c", "Taxable amount of CCC loans forfeited", 1),
    _field("6a", "Crop insurance proceeds and federal crop disaster payments received in 2025", 1),
    _field("6b", "Taxable amount of crop insurance and disaster payments", 1),
    _field("6c", "Election to defer crop insurance or disaster proceeds to 2026", 1, FieldDataType.BOOLEAN),
    _field("6d", "Crop insurance or disaster proceeds deferred from 2024", 1),
    _field("7", "Custom hire (machine work) income", 1),
    _field("8", "Other farm income, including fuel tax credits or refunds", 1),
    _field("9", "Gross income under cash method; accrual filers enter Part III line 50", 1, dependencies=("1c", "2", "3b", "4b", "5a", "5c", "6b", "6d", "7", "8"), operation="sum"),
]

for line, label in _EXPENSE_LABELS.items():
    _FIELDS.append(_field(str(line), label, 1))

for suffix in "abcdef":
    _FIELDS.append(_field(f"32{suffix}.description", f"Other farm expense {suffix.upper()} description", 1, FieldDataType.TEXT))
    _FIELDS.append(_field(f"32{suffix}.amount", f"Other farm expense {suffix.upper()} amount", 1))

_FIELDS.extend((
    _field("33", "Total farm expenses; add lines 10 through 32f", 1, dependencies=tuple(str(line) for line in _EXPENSE_LABELS) + tuple(f"32{x}.amount" for x in "abcdef"), operation="sum"),
    _field("34", "Net farm profit or loss; subtract line 33 from line 9", 1, dependencies=("9", "33"), operation="subtract", external=("Schedule 1 line 6; Schedule SE line 1a when applicable",)),
    _field("35", "Reserved for future use", 1, FieldDataType.TEXT),
    _field("36a", "All investment in this farming activity is at risk", 1, FieldDataType.BOOLEAN),
    _field("36b", "Some investment in this farming activity is not at risk", 1, FieldDataType.BOOLEAN, external=("Form 6198, when required",)),
    _field("37", "Sales of livestock, produce, grains and other products under accrual method", 2),
    _field("38a", "Cooperative distributions under accrual method", 2),
    _field("38b", "Taxable amount of cooperative distributions", 2),
    _field("39a", "Agricultural program payments under accrual method", 2),
    _field("39b", "Taxable amount of agricultural program payments", 2),
    _field("40a", "Commodity Credit Corporation loans reported under election", 2),
    _field("40b", "CCC loans forfeited", 2),
    _field("40c", "Taxable amount of CCC loans forfeited", 2),
    _field("41", "Crop insurance proceeds under accrual method", 2),
    _field("42", "Custom hire (machine work) income under accrual method", 2),
    _field("43", "Other farm income under accrual method", 2),
    _field("44", "Add accrual income lines 37 through 43 using taxable amount columns", 2, dependencies=("37", "38b", "39b", "40a", "40c", "41", "42", "43"), operation="sum"),
    _field("45", "Inventory of farm products at beginning of year", 2),
    _field("46", "Cost of farm products purchased during year", 2),
    _field("47", "Add lines 45 and 46", 2, dependencies=("45", "46"), operation="sum"),
    _field("48", "Inventory of farm products at end of year", 2),
    _field("49", "Cost of farm products sold; subtract line 48 from line 47", 2, dependencies=("47", "48"), operation="subtract"),
    _field("50", "Gross income under accrual method; subtract line 49 from line 44", 2, dependencies=("44", "49"), operation="subtract"),
))

SCHEDULEF_2025 = FormCatalog("1040-SF", 2025, SCHEDULEF_SOURCE_ID, SCHEDULEF_URL, tuple(_FIELDS))

if errors := SCHEDULEF_2025.validate():
    raise ValueError(f"invalid extracted Schedule F catalog: {errors}")
