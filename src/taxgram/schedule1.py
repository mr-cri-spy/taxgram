"""Extracted Schedule 1 (Form 1040) 2025 field catalog.

Source: IRS Schedule 1 (2025), https://www.irs.gov/pub/irs-prior/f1040s1--2025.pdf.
Field definitions and printed arithmetic are extracted candidates, not reviewed tax rules.
"""
from __future__ import annotations

from .forms import CatalogStatus, FieldDataType, FormCatalog, FormFieldDefinition


SCHEDULE1_SOURCE_ID = "irs:schedule1:2025:v1"
SCHEDULE1_URL = "https://www.irs.gov/pub/irs-prior/f1040s1--2025.pdf"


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
        field_id=f"schedule1:2025:line:{line}",
        form_id="1040-S1",
        tax_year=2025,
        line_code=line,
        label=label,
        page=page,
        data_type=data_type,
        source_id=SCHEDULE1_SOURCE_ID,
        external_references=external,
        dependencies=dependencies,
        operation=operation,
        status=CatalogStatus.EXTRACTED,
    )


_FIELDS = (
    _field("header.name", "Name shown on Form 1040, 1040-SR, or 1040-NR", 1, FieldDataType.TEXT),
    _field("header.ssn", "Taxpayer social security number", 1, FieldDataType.SSN),
    _field("header.1099k_personal_loss", "2025 Form 1099-K amount included in error or for personal items sold at a loss", 1),
    _field("1", "Taxable refunds, credits, or offsets of state and local income taxes", 1),
    _field("2a", "Alimony received", 1),
    _field("2b", "Date of original divorce or separation agreement", 1, FieldDataType.DATE),
    _field("3", "Business income or (loss)", 1, external=("Schedule C",)),
    _field("4", "Other gains or (losses)", 1),
    _field("4.form4797", "Other gains or losses include Form 4797", 1, FieldDataType.BOOLEAN),
    _field("4.form4684", "Other gains or losses include Form 4684", 1, FieldDataType.BOOLEAN),
    _field("5", "Rental real estate, royalties, partnerships, S corporations, trusts, etc.", 1, external=("Schedule E",)),
    _field("6", "Farm income or (loss)", 1, external=("Schedule F",)),
    _field("7", "Unemployment compensation", 1),
    _field("7.repaid_checkbox", "Repaid a 2025 unemployment overpayment", 1, FieldDataType.BOOLEAN),
    _field("7.repaid_amount", "Amount of 2025 unemployment overpayment repaid", 1),
    _field("8a", "Net operating loss", 1),
    _field("8b", "Gambling", 1),
    _field("8c", "Cancellation of debt", 1),
    _field("8d", "Foreign earned income exclusion from Form 2555", 1),
    _field("8e", "Income from Form 8853", 1),
    _field("8f", "Income from Form 8889", 1),
    _field("8g", "Alaska Permanent Fund dividends", 1),
    _field("8h", "Jury duty pay", 1),
    _field("8i", "Prizes and awards", 1),
    _field("8j", "Activity not engaged in for profit income", 1),
    _field("8k", "Stock options", 1),
    _field("8l", "Income from rental of personal property engaged in for profit but not in the rental business", 1),
    _field("8m", "Olympic and Paralympic medals and USOC prize money", 1),
    _field("8n", "Section 951(a) inclusion", 1),
    _field("8o", "Section 951A(a) inclusion", 1),
    _field("8p", "Section 461(l) excess business loss adjustment", 1),
    _field("8q", "Taxable distributions from an ABLE account", 1),
    _field("8r", "Scholarship and fellowship grants not reported on Form W-2", 1),
    _field("8s", "Nontaxable amount of Medicaid waiver payments included on Form 1040 line 1a or 1d", 1),
    _field("8t", "Pension or annuity from a nonqualified deferred compensation or nongovernmental section 457 plan", 1),
    _field("8u", "Wages earned while incarcerated", 1),
    _field("8v", "Digital assets received as ordinary income not reported elsewhere", 1),
    _field("8z.description", "Other income description", 1, FieldDataType.TEXT),
    _field("8z.amount", "Other income amount", 1),
    _field("9", "Total other income; add lines 8a through 8z", 1, dependencies=(
        "8a", "8b", "8c", "8d", "8e", "8f", "8g", "8h", "8i", "8j", "8k", "8l",
        "8m", "8n", "8o", "8p", "8q", "8r", "8s", "8t", "8u", "8v", "8z.amount",
    ), operation="sum"),
    _field("10", "Additional income; combine lines 1 through 7 and 9", 1, dependencies=(
        "1", "2a", "3", "4", "5", "6", "7", "9",
    ), operation="sum"),
    _field("11", "Educator expenses", 2),
    _field("12", "Certain business expenses of reservists, performing artists, and fee-basis government officials", 2, external=("Form 2106",)),
    _field("13", "Health savings account deduction", 2, external=("Form 8889",)),
    _field("14", "Moving expenses for members of the Armed Forces", 2, external=("Form 3903",)),
    _field("14.storage_only", "Claiming only storage fees on line 14", 2, FieldDataType.BOOLEAN),
    _field("15", "Deductible part of self-employment tax", 2, external=("Schedule SE",)),
    _field("16", "Self-employed SEP, SIMPLE, and qualified plans", 2),
    _field("17", "Self-employed health insurance deduction", 2),
    _field("18", "Penalty on early withdrawal of savings", 2),
    _field("19a", "Alimony paid", 2),
    _field("19b", "Recipient social security number", 2, FieldDataType.SSN),
    _field("19c", "Date of original divorce or separation agreement", 2, FieldDataType.DATE),
    _field("20", "IRA deduction", 2),
    _field("20.mfs_lived_apart", "Married filing separately and lived apart from spouse for entire year", 2, FieldDataType.BOOLEAN),
    _field("21", "Student loan interest deduction", 2),
    _field("22", "Reserved for future use", 2),
    _field("23", "Archer MSA deduction", 2),
    _field("24a", "Jury duty pay adjustment", 2),
    _field("24b", "Deductible expenses related to line 8l personal property rental income", 2),
    _field("24c", "Nontaxable value of Olympic and Paralympic medals and USOC prize money reported on line 8m", 2),
    _field("24d", "Reforestation amortization and expenses", 2),
    _field("24e", "Repayment of supplemental unemployment benefits under the Trade Act of 1974", 2),
    _field("24f", "Contributions to section 501(c)(18)(D) pension plans", 2),
    _field("24g", "Contributions by certain chaplains to section 403(b) plans", 2),
    _field("24h", "Attorney fees and court costs for certain unlawful discrimination claims", 2),
    _field("24i", "Attorney fees and court costs related to an IRS information award", 2),
    _field("24j", "Housing deduction from Form 2555", 2),
    _field("24k", "Excess deductions of section 67(e) expenses from Schedule K-1 (Form 1041)", 2),
    _field("24z.description", "Other adjustment description", 2, FieldDataType.TEXT),
    _field("24z.amount", "Other adjustment amount", 2),
    _field("25", "Total other adjustments; add lines 24a through 24z", 2, dependencies=(
        "24a", "24b", "24c", "24d", "24e", "24f", "24g", "24h", "24i", "24j", "24k", "24z.amount",
    ), operation="sum"),
    _field("26", "Total adjustments; add lines 11 through 23 and 25", 2, dependencies=(
        "11", "12", "13", "14", "15", "16", "17", "18", "19a", "20", "21", "22", "23", "25",
    ), operation="sum"),
)

SCHEDULE1_2025 = FormCatalog(
    "1040-S1", 2025, SCHEDULE1_SOURCE_ID, SCHEDULE1_URL, _FIELDS
)

if errors := SCHEDULE1_2025.validate():
    raise ValueError(f"invalid extracted Schedule 1 catalog: {errors}")
