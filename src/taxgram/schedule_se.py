"""Extracted Schedule SE (Form 1040) 2025 self-employment tax field catalog.

Source: IRS Schedule SE (2025), https://www.irs.gov/pub/irs-prior/f1040sse--2025.pdf.
This is an extracted form model, not a reviewed self-employment tax calculator.
"""
from __future__ import annotations

from .forms import CatalogStatus, FieldDataType, FormCatalog, FormFieldDefinition

SCHEDULESE_SOURCE_ID = "irs:schedule-se:2025:v1"
SCHEDULESE_URL = "https://www.irs.gov/pub/irs-prior/f1040sse--2025.pdf"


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
        field_id=f"schedule-se:2025:line:{line}",
        form_id="1040-SSE",
        tax_year=2025,
        line_code=line,
        label=label,
        page=page,
        data_type=data_type,
        source_id=SCHEDULESE_SOURCE_ID,
        external_references=external,
        dependencies=dependencies,
        operation=operation,
        status=CatalogStatus.EXTRACTED,
    )


_FIELDS = (
    _field("A", "Minister, member of religious order or Christian Science practitioner filed Form 4361 and had at least $400 of other net earnings", 1, FieldDataType.BOOLEAN),
    _field("1a", "Net farm profit or loss", 1, external=("Schedule F line 34; Schedule K-1 (Form 1065), box 14 code A",)),
    _field("1b", "Conservation Reserve Program payments included in farm income for recipients of Social Security retirement or disability benefits", 1, external=("Schedule F line 4b; Schedule K-1 box 20 code AQ",)),
    _field("2", "Net profit or loss from Schedule C and nonfarm partnership income", 1, external=("Schedule C line 31; Schedule K-1 (Form 1065), box 14 code A",)),
    _field("3", "Combine lines 1a, 1b and 2", 1, dependencies=("1a", "1b", "2"), operation="sum"),
    _field("4a", "Net earnings from self-employment; multiply positive line 3 by 92.35%, otherwise use line 3", 1, dependencies=("3",), operation="multiply_0_9235_if_positive"),
    _field("4b", "Total optional-method net earnings from lines 15 and 17", 1, dependencies=("15", "17"), operation="sum"),
    _field("4c", "Combine lines 4a and 4b; self-employment tax threshold is $400", 1, dependencies=("4a", "4b"), operation="sum_threshold_400"),
    _field("5a", "Church employee income from Form W-2", 1),
    _field("5b", "Church employee net earnings; multiply line 5a by 92.35%, amounts below $100 become zero", 1, dependencies=("5a",), operation="multiply_0_9235_floor_100"),
    _field("6", "Add lines 4c and 5b", 1, dependencies=("4c", "5b"), operation="sum"),
    _field("7", "2025 maximum Social Security wage base", 1, external=("2025 Social Security wage base: $176,100",)),
    _field("8a", "Social Security wages, tips and railroad retirement tier 1 compensation", 1, external=("Form W-2 boxes 3 and 7",)),
    _field("8b", "Unreported tips subject to Social Security tax", 1, external=("Form 4137 line 10",)),
    _field("8c", "Wages subject to Social Security tax", 1, external=("Form 8919 line 10",)),
    _field("8d", "Add lines 8a, 8b and 8c", 1, dependencies=("8a", "8b", "8c"), operation="sum"),
    _field("9", "Remaining Social Security wage base; subtract line 8d from line 7, floor at zero", 1, dependencies=("7", "8d"), operation="subtract_floor_zero"),
    _field("10", "Social Security portion of self-employment tax; smaller of lines 6 or 9 times 12.4%", 1, dependencies=("6", "9"), operation="minimum_then_multiply_0_124"),
    _field("11", "Medicare portion of self-employment tax; multiply line 6 by 2.9%", 1, dependencies=("6",), operation="multiply_0_029"),
    _field("12", "Self-employment tax; add lines 10 and 11", 1, dependencies=("10", "11"), operation="sum", external=("Schedule 2 line 4",)),
    _field("13", "Deduction for one-half of self-employment tax; multiply line 12 by 50%", 1, dependencies=("12",), operation="multiply_0_5", external=("Schedule 1 line 15",)),
    _field("14", "Maximum income for optional methods in 2025", 2, external=("2025 optional method maximum: $7,240",)),
    _field("15", "Farm optional method amount; smaller of two-thirds of gross farm income or line 14", 2, external=("Schedule F line 9",)),
    _field("16", "Subtract line 15 from line 14", 2, dependencies=("14", "15"), operation="subtract"),
    _field("17", "Nonfarm optional method amount; smaller of two-thirds of gross nonfarm income or line 16", 2, external=("Schedule C line 7; Schedule K-1 (Form 1065), box 14 code C",)),
)

SCHEDULESE_2025 = FormCatalog("1040-SSE", 2025, SCHEDULESE_SOURCE_ID, SCHEDULESE_URL, _FIELDS)

if errors := SCHEDULESE_2025.validate():
    raise ValueError(f"invalid extracted Schedule SE catalog: {errors}")
