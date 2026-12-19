"""Extracted Schedule 2 (Form 1040) 2025 field catalog.

Source: IRS Schedule 2 (2025), https://www.irs.gov/pub/irs-prior/f1040s2--2025.pdf.
Field definitions and printed arithmetic are extracted candidates, not reviewed tax rules.
"""
from __future__ import annotations

from .forms import CatalogStatus, FieldDataType, FormCatalog, FormFieldDefinition


SCHEDULE2_SOURCE_ID = "irs:schedule2:2025:v1"
SCHEDULE2_URL = "https://www.irs.gov/pub/irs-prior/f1040s2--2025.pdf"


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
        field_id=f"schedule2:2025:line:{line}",
        form_id="1040-S2",
        tax_year=2025,
        line_code=line,
        label=label,
        page=page,
        data_type=data_type,
        source_id=SCHEDULE2_SOURCE_ID,
        external_references=external,
        dependencies=dependencies,
        operation=operation,
        status=CatalogStatus.EXTRACTED,
    )


_FIELDS = (
    _field("header.name", "Name shown on Form 1040, 1040-SR, or 1040-NR", 1, FieldDataType.TEXT),
    _field("header.ssn", "Taxpayer social security number", 1, FieldDataType.SSN),
    _field("1a", "Excess advance premium tax credit repayment", 1, external=("Form 8962",)),
    _field("1b", "Repayment of new clean vehicle credit transferred to a registered dealer", 1, external=("Form 8936 and Schedule A (Form 8936), Part II",)),
    _field("1c", "Repayment of previously owned clean vehicle credit transferred to a registered dealer", 1, external=("Form 8936 and Schedule A (Form 8936), Part IV",)),
    _field("1d", "Recapture of net EPE from Form 4255, line 2a, column (l)", 1, external=("Form 4255",)),
    _field("1e.i", "Excessive payment on gross EPE relates to Schedule 2 line 1a", 1, FieldDataType.BOOLEAN),
    _field("1e.ii", "Excessive payment on gross EPE relates to Schedule 2 line 1c", 1, FieldDataType.BOOLEAN),
    _field("1e.iii", "Excessive payment on gross EPE relates to Schedule 2 line 1d", 1, FieldDataType.BOOLEAN),
    _field("1e.iv", "Excessive payment on gross EPE relates to Form 4255 line 2a", 1, FieldDataType.BOOLEAN),
    _field("1e.amount", "Excessive payments on gross EPE amount", 1, external=("Form 4255",)),
    _field("1f.i", "20% excessive payment relates to Schedule 2 line 1a", 1, FieldDataType.BOOLEAN),
    _field("1f.ii", "20% excessive payment relates to Schedule 2 line 1c", 1, FieldDataType.BOOLEAN),
    _field("1f.iii", "20% excessive payment relates to Schedule 2 line 1d", 1, FieldDataType.BOOLEAN),
    _field("1f.iv", "20% excessive payment relates to Form 4255 line 2a", 1, FieldDataType.BOOLEAN),
    _field("1f.amount", "20% excessive payment amount", 1, external=("Form 4255",)),
    _field("1y.description", "Other additions to tax description", 1, FieldDataType.TEXT),
    _field("1y.amount", "Other additions to tax amount", 1),
    _field("1z", "Add lines 1a through 1y", 1, dependencies=("1a", "1b", "1c", "1d", "1e.amount", "1f.amount", "1y.amount"), operation="sum"),
    _field("2", "Alternative minimum tax", 1, external=("Form 6251",)),
    _field("3", "Add lines 1z and 2; enter on Form 1040 line 17", 1, dependencies=("1z", "2"), operation="sum"),
    _field("4", "Self-employment tax", 1, external=("Schedule SE",)),
    _field("4.exemption.4361", "Self-employment tax exemption under Form 4361", 1, FieldDataType.BOOLEAN),
    _field("4.exemption.4029", "Self-employment tax exemption under Form 4029", 1, FieldDataType.BOOLEAN),
    _field("4.exemption.other", "Other self-employment tax exemption checkbox", 1, FieldDataType.BOOLEAN),
    _field("5", "Social security and Medicare tax on unreported tip income", 1, external=("Form 4137",)),
    _field("6", "Uncollected social security and Medicare tax on wages", 1, external=("Form 8919",)),
    _field("7", "Total additional social security and Medicare tax; add lines 5 and 6", 1, dependencies=("5", "6"), operation="sum"),
    _field("8", "Additional tax on IRAs or other tax-favored accounts", 1, external=("Form 5329",)),
    _field("8.not_required", "Form 5329 not required", 1, FieldDataType.BOOLEAN),
    _field("9", "Household employment taxes", 1, external=("Schedule H",)),
    _field("10", "Reserved for future use", 1),
    _field("11", "Additional Medicare Tax", 1, external=("Form 8959",)),
    _field("12", "Net investment income tax", 1, external=("Form 8960",)),
    _field("13", "Uncollected social security, Medicare, or RRTA tax on tips or group-term life insurance from Form W-2 box 12", 1),
    _field("14", "Interest on tax due on installment income from sale of certain residential lots and timeshares", 1),
    _field("15", "Interest on deferred tax on gain from certain installment sales with sales price over $150,000", 1),
    _field("16", "Recapture of low-income housing credit", 1, external=("Form 8611",)),
    _field("17a.description", "Recapture of other credits description, including type and form number", 2, FieldDataType.TEXT),
    _field("17a.amount", "Recapture of other credits amount", 2),
    _field("17b", "Recapture of federal mortgage subsidy", 2),
    _field("17c", "Additional tax on HSA distributions", 2, external=("Form 8889",)),
    _field("17d", "Additional tax on HSA because taxpayer did not remain an eligible individual", 2, external=("Form 8889",)),
    _field("17e", "Additional tax on Archer MSA distributions", 2, external=("Form 8853",)),
    _field("17f", "Additional tax on Medicare Advantage MSA distributions", 2, external=("Form 8853",)),
    _field("17g", "Recapture of charitable contribution deduction related to fractional interest in tangible personal property", 2),
    _field("17h", "Income from nonqualified deferred compensation plan that fails section 409A", 2),
    _field("17i", "Compensation from nonqualified deferred compensation plan described in section 457A", 2),
    _field("17j", "Section 72(m)(5) excess benefits tax", 2),
    _field("17k", "Golden parachute payments", 2),
    _field("17l", "Tax on accumulation distribution of trusts", 2),
    _field("17m", "Excise tax on insider stock compensation from an expatriated corporation", 2),
    _field("17n", "Look-back interest under section 167(g) or 460(b)", 2, external=("Forms 8697 or 8866",)),
    _field("17o", "Tax on non-effectively connected income for part of year as nonresident alien", 2, external=("Form 1040-NR",)),
    _field("17p", "Interest from Form 8621 line 16f relating to section 1291 fund distributions or dispositions", 2, external=("Form 8621",)),
    _field("17q", "Interest from Form 8621 line 24", 2, external=("Form 8621",)),
    _field("17z.description", "Any other taxes description", 2, FieldDataType.TEXT),
    _field("17z.amount", "Any other taxes amount", 2),
    _field("18", "Total additional taxes; add lines 17a through 17z", 2, dependencies=(
        "17a.amount", "17b", "17c", "17d", "17e", "17f", "17g", "17h", "17i", "17j",
        "17k", "17l", "17m", "17n", "17o", "17p", "17q", "17z.amount",
    ), operation="sum"),
    _field("19", "Recapture of net EPE from Form 4255 line 1d, column (l)", 2, external=("Form 4255",)),
    _field("20", "Section 965 net tax liability installment", 2, external=("Form 965-A",)),
    _field("21", "Total other taxes; add lines 4, 7 through 16, 18, and 19; enter on Form 1040 line 23", 2, dependencies=(
        "4", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "18", "19",
    ), operation="sum"),
)

SCHEDULE2_2025 = FormCatalog(
    "1040-S2", 2025, SCHEDULE2_SOURCE_ID, SCHEDULE2_URL, _FIELDS
)

if errors := SCHEDULE2_2025.validate():
    raise ValueError(f"invalid extracted Schedule 2 catalog: {errors}")
