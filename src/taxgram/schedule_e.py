"""Extracted Schedule E (Form 1040) 2025 field catalog.

Source: IRS Schedule E (2025), https://www.irs.gov/pub/irs-prior/f1040se--2025.pdf.
The catalog preserves the printed multi-activity sections and is not an approved tax rule.
"""
from __future__ import annotations

from .forms import CatalogStatus, FieldDataType, FormCatalog, FormFieldDefinition

SCHEDULEE_SOURCE_ID = "irs:schedule-e:2025:v1"
SCHEDULEE_URL = "https://www.irs.gov/pub/irs-prior/f1040se--2025.pdf"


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
        field_id=f"schedulee:2025:line:{line}",
        form_id="1040-SE",
        tax_year=2025,
        line_code=line,
        label=label,
        page=page,
        data_type=data_type,
        source_id=SCHEDULEE_SOURCE_ID,
        external_references=external,
        dependencies=dependencies,
        operation=operation,
        status=CatalogStatus.EXTRACTED,
    )


_FIELDS: list[FormFieldDefinition] = [
    _field("A.1099_required", "Made payments requiring Form 1099 filing during 2025", 1, FieldDataType.BOOLEAN),
    _field("B.1099_filed", "Filed or will file required Forms 1099", 1, FieldDataType.BOOLEAN),
]

_PROPERTIES = ("A", "B", "C")
for property_id in _PROPERTIES:
    _FIELDS.extend((
        _field(f"1a.{property_id}", f"Property {property_id}: physical address", 1, FieldDataType.TEXT),
        _field(f"1b.{property_id}", f"Property {property_id}: type of property", 1, FieldDataType.TEXT),
        _field(f"2.{property_id}.fair_rental_days", f"Property {property_id}: fair rental days", 1, FieldDataType.NUMBER),
        _field(f"2.{property_id}.personal_use_days", f"Property {property_id}: personal use days", 1, FieldDataType.NUMBER),
        _field(f"2.{property_id}.qjv", f"Property {property_id}: qualified joint venture", 1, FieldDataType.BOOLEAN),
        _field(f"3.{property_id}", f"Property {property_id}: rents received", 1),
        _field(f"4.{property_id}", f"Property {property_id}: royalties received", 1),
    ))

_EXPENSE_LABELS = {
    5: "Advertising",
    6: "Auto and travel",
    7: "Cleaning and maintenance",
    8: "Commissions",
    9: "Insurance",
    10: "Legal and other professional fees",
    11: "Management fees",
    12: "Mortgage interest paid to banks",
    13: "Other interest",
    14: "Repairs",
    15: "Supplies",
    16: "Taxes",
    17: "Utilities",
    18: "Depreciation expense or depletion",
    19: "Other expenses",
}
for line, label in _EXPENSE_LABELS.items():
    for property_id in _PROPERTIES:
        _FIELDS.append(_field(f"{line}.{property_id}", f"Property {property_id}: {label}", 1))

for property_id in _PROPERTIES:
    _FIELDS.append(_field(
        f"20.{property_id}",
        f"Property {property_id}: total expenses, lines 5 through 19",
        1,
        dependencies=tuple(f"{line}.{property_id}" for line in _EXPENSE_LABELS),
        operation="sum",
    ))
    _FIELDS.append(_field(
        f"21.{property_id}",
        f"Property {property_id}: net rental or royalty income/loss",
        1,
        dependencies=(f"3.{property_id}", f"4.{property_id}", f"20.{property_id}"),
        operation="rents_plus_royalties_minus_expenses",
    ))
    _FIELDS.append(_field(
        f"22.{property_id}",
        f"Property {property_id}: deductible rental real estate loss after limitation",
        1,
        dependencies=(f"21.{property_id}",),
        operation="passive_rental_loss_limitation",
        external=("Form 8582 and Form 6198, when required",),
    ))

_FIELDS.extend((
    _field("23a", "Total rents received for all rental properties", 1, dependencies=tuple(f"3.{p}" for p in _PROPERTIES), operation="sum"),
    _field("23b", "Total royalties received for all royalty properties", 1, dependencies=tuple(f"4.{p}" for p in _PROPERTIES), operation="sum"),
    _field("23c", "Total mortgage interest paid for all properties", 1, dependencies=tuple(f"12.{p}" for p in _PROPERTIES), operation="sum"),
    _field("23d", "Total depreciation or depletion for all properties", 1, dependencies=tuple(f"18.{p}" for p in _PROPERTIES), operation="sum"),
    _field("23e", "Total expenses for all properties", 1, dependencies=tuple(f"20.{p}" for p in _PROPERTIES), operation="sum"),
    _field("24", "Income; add positive amounts shown on line 21, excluding losses", 1, dependencies=tuple(f"21.{p}" for p in _PROPERTIES), operation="sum_positive_only"),
    _field("25", "Losses; add royalty losses from line 21 and rental losses from line 22", 1, dependencies=tuple([f"21.{p}" for p in _PROPERTIES] + [f"22.{p}" for p in _PROPERTIES]), operation="sum_losses"),
    _field("26", "Total rental real estate and royalty income or loss; combine lines 24 and 25", 1, dependencies=("24", "25"), operation="sum"),
    _field("27", "Reporting prior-year unallowed losses or unreimbursed partnership expenses", 2, FieldDataType.BOOLEAN),
))

for entity in ("A", "B", "C", "D"):
    _FIELDS.extend((
        _field(f"28.{entity}.name", f"Partnership/S corporation {entity}: name", 2, FieldDataType.TEXT),
        _field(f"28.{entity}.entity_type", f"Partnership/S corporation {entity}: P or S entity type", 2, FieldDataType.TEXT),
        _field(f"28.{entity}.foreign", f"Partnership/S corporation {entity}: foreign entity", 2, FieldDataType.BOOLEAN),
        _field(f"28.{entity}.ein", f"Partnership/S corporation {entity}: EIN", 2, FieldDataType.TEXT),
        _field(f"28.{entity}.basis_required", f"Partnership/S corporation {entity}: basis computation required", 2, FieldDataType.BOOLEAN),
        _field(f"28.{entity}.not_at_risk", f"Partnership/S corporation {entity}: amount not at risk", 2, FieldDataType.BOOLEAN),
    ))

_FIELDS.extend((
    _field("29a.h", "Total passive income from Schedule K-1", 2),
    _field("29a.k", "Total nonpassive income from Schedule K-1", 2),
    _field("29b.g", "Total passive loss allowed", 2),
    _field("29b.i", "Total nonpassive loss allowed", 2),
    _field("29b.j", "Total section 179 expense deduction", 2),
    _field("30", "Partnership and S corporation income; add columns (h) and (k) of line 29a", 2, dependencies=("29a.h", "29a.k"), operation="sum"),
    _field("31", "Partnership and S corporation losses; add columns (g), (i), and (j) of line 29b", 2, dependencies=("29b.g", "29b.i", "29b.j"), operation="sum"),
    _field("32", "Total partnership and S corporation income or loss; combine lines 30 and 31", 2, dependencies=("30", "31"), operation="income_minus_losses"),
))

for entity in ("A", "B"):
    _FIELDS.extend((
        _field(f"33.{entity}.name", f"Estate/trust {entity}: name", 2, FieldDataType.TEXT),
        _field(f"33.{entity}.ein", f"Estate/trust {entity}: EIN", 2, FieldDataType.TEXT),
        _field(f"33.{entity}.c", f"Estate/trust {entity}: passive deduction or loss allowed", 2),
        _field(f"33.{entity}.d", f"Estate/trust {entity}: passive income from Schedule K-1", 2),
        _field(f"33.{entity}.e", f"Estate/trust {entity}: nonpassive deduction or loss from Schedule K-1", 2),
        _field(f"33.{entity}.f", f"Estate/trust {entity}: other income from Schedule K-1", 2),
    ))

_FIELDS.extend((
    _field("34a.d", "Total passive income from estate/trust Schedule K-1s", 2),
    _field("34a.f", "Total other income from estate/trust Schedule K-1s", 2),
    _field("34b.c", "Total passive deductions or losses allowed", 2),
    _field("34b.e", "Total nonpassive deductions or losses", 2),
    _field("35", "Estate and trust income; add columns (d) and (f) of line 34a", 2, dependencies=("34a.d", "34a.f"), operation="sum"),
    _field("36", "Estate and trust losses; add columns (c) and (e) of line 34b", 2, dependencies=("34b.c", "34b.e"), operation="sum"),
    _field("37", "Total estate and trust income or loss; combine lines 35 and 36", 2, dependencies=("35", "36"), operation="income_minus_losses"),
    _field("38.name", "REMIC residual holder name", 2, FieldDataType.TEXT),
    _field("38.ein", "REMIC residual holder EIN", 2, FieldDataType.TEXT),
    _field("38.c", "REMIC excess inclusion from Schedule Q line 2c", 2),
    _field("38.d", "REMIC taxable income or net loss from Schedule Q line 1b", 2),
    _field("38.e", "REMIC income from Schedule Q line 3b", 2),
    _field("39", "REMIC income; combine columns (d) and (e) only", 2, dependencies=("38.d", "38.e"), operation="sum"),
    _field("40", "Net farm rental income or loss from Form 4835", 2, external=("Form 4835",)),
    _field("41", "Total Schedule E income or loss; combine lines 26, 32, 37, 39 and 40", 2, dependencies=("26", "32", "37", "39", "40"), operation="sum", external=("Schedule 1, line 5",)),
    _field("42", "Reconciliation of farming and fishing income", 2, external=("Form 4835 and Schedule K-1 statements",)),
    _field("43", "Reconciliation for real estate professionals", 2),
))

SCHEDULEE_2025 = FormCatalog("1040-SE", 2025, SCHEDULEE_SOURCE_ID, SCHEDULEE_URL, tuple(_FIELDS))

if errors := SCHEDULEE_2025.validate():
    raise ValueError(f"invalid extracted Schedule E catalog: {errors}")
