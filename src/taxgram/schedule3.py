"""Extracted Schedule 3 (Form 1040) 2025 field catalog.

Source: IRS Schedule 3 (2025), https://www.irs.gov/pub/irs-prior/f1040s3--2025.pdf.
Fields and printed subtotal relationships remain extracted candidates, not reviewed tax rules.
"""
from __future__ import annotations

from .forms import CatalogStatus, FieldDataType, FormCatalog, FormFieldDefinition

SCHEDULE3_SOURCE_ID = "irs:schedule3:2025:v1"
SCHEDULE3_URL = "https://www.irs.gov/pub/irs-prior/f1040s3--2025.pdf"


def _field(
    line: str,
    label: str,
    page: int = 1,
    data_type: FieldDataType = FieldDataType.MONEY,
    *,
    dependencies: tuple[str, ...] = (),
    operation: str | None = None,
    external: tuple[str, ...] = (),
) -> FormFieldDefinition:
    return FormFieldDefinition(
        field_id=f"schedule3:2025:line:{line}",
        form_id="1040-S3",
        tax_year=2025,
        line_code=line,
        label=label,
        page=page,
        data_type=data_type,
        source_id=SCHEDULE3_SOURCE_ID,
        external_references=external,
        dependencies=dependencies,
        operation=operation,
        status=CatalogStatus.EXTRACTED,
    )


_FIELDS = (
    _field("1", "Foreign tax credit", external=("Form 1116",)),
    _field("2", "Credit for child and dependent care expenses", external=("Form 2441, line 11",)),
    _field("3", "Education credits", external=("Form 8863, line 19",)),
    _field("4", "Retirement savings contributions credit", external=("Form 8880",)),
    _field("5a", "Residential clean energy credit", external=("Form 5695, line 15",)),
    _field("5b", "Energy efficient home improvement credit", external=("Form 5695, line 32",)),
    _field("6a", "General business credit", external=("Form 3800",)),
    _field("6b", "Credit for prior year minimum tax", external=("Form 8801",)),
    _field("6c", "Adoption credit", external=("Form 8839",)),
    _field("6d", "Credit for the elderly or disabled", external=("Schedule R",)),
    _field("6e", "Reserved for future use", data_type=FieldDataType.TEXT),
    _field("6f", "Clean vehicle credit", external=("Form 8936",)),
    _field("6g", "Mortgage interest credit", external=("Form 8396",)),
    _field("6h", "District of Columbia first-time homebuyer credit", external=("Form 8859",)),
    _field("6i", "Qualified electric vehicle credit", external=("Form 8834",)),
    _field("6j", "Alternative fuel vehicle refueling property credit", external=("Form 8911",)),
    _field("6k", "Credit to holders of tax credit bonds", external=("Form 8912",)),
    _field("6l", "Amount from Form 8978, line 14", external=("Form 8978, line 14",)),
    _field("6m", "Credit for previously owned clean vehicles", external=("Form 8936",)),
    _field("6z.description", "Other nonrefundable credits description", data_type=FieldDataType.TEXT),
    _field("6z.amount", "Other nonrefundable credits amount"),
    _field("7", "Total other nonrefundable credits; add lines 6a through 6z", dependencies=(
        "6a", "6b", "6c", "6d", "6f", "6g", "6h", "6i", "6j", "6k", "6l", "6m", "6z.amount",
    ), operation="sum"),
    _field("8", "Total nonrefundable credits; add lines 1 through 4, 5a, 5b and 7; report on Form 1040 line 20", dependencies=(
        "1", "2", "3", "4", "5a", "5b", "7",
    ), operation="sum"),
    _field("9", "Net premium tax credit", external=("Form 8962",)),
    _field("10", "Amount paid with request for extension to file"),
    _field("11", "Excess social security and tier 1 RRTA tax withheld"),
    _field("12", "Credit for federal tax on fuels", external=("Form 4136",)),
    _field("13a", "Form 2439 credit", external=("Form 2439",)),
    _field("13b", "Section 1341 credit for repayment of amounts included in income from earlier years"),
    _field("13c", "Net elective payment election amount", external=("Form 3800, Part III, line 6, column (j)",)),
    _field("13d", "Deferred amount of net section 965 tax liability"),
    _field("13z.description", "Other refundable credits description", data_type=FieldDataType.TEXT),
    _field("13z.amount", "Other refundable credits amount"),
    _field("14", "Total other payments or refundable credits; add lines 13a through 13z", dependencies=(
        "13a", "13b", "13c", "13d", "13z.amount",
    ), operation="sum"),
    _field("15", "Total other payments and refundable credits; add lines 9 through 12 and 14; report on Form 1040 line 31", dependencies=(
        "9", "10", "11", "12", "14",
    ), operation="sum"),
)

SCHEDULE3_2025 = FormCatalog("1040-S3", 2025, SCHEDULE3_SOURCE_ID, SCHEDULE3_URL, _FIELDS)

if errors := SCHEDULE3_2025.validate():
    raise ValueError(f"invalid extracted Schedule 3 catalog: {errors}")
