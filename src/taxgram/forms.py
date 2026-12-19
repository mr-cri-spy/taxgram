"""Extracted Form 1040 (2025) field inventory with explicit on-form dependencies.

Source: IRS Form 1040 (2025), https://www.irs.gov/pub/irs-prior/f1040--2025.pdf
The catalog is extracted from the official two-page form and remains unreviewed.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


FORM1040_2025_SOURCE_ID = "irs:form1040:2025:v1"
FORM1040_2025_URL = "https://www.irs.gov/pub/irs-prior/f1040--2025.pdf"


class FieldDataType(StrEnum):
    MONEY = "money"
    BOOLEAN = "boolean"
    TEXT = "text"
    DATE = "date"
    SSN = "ssn"
    ROUTING_NUMBER = "routing_number"
    ACCOUNT_NUMBER = "account_number"


class CatalogStatus(StrEnum):
    EXTRACTED = "extracted"
    REVIEWED = "reviewed"


@dataclass(frozen=True, slots=True)
class FormFieldDefinition:
    field_id: str
    form_id: str
    tax_year: int
    line_code: str
    label: str
    page: int
    data_type: FieldDataType
    source_id: str
    external_references: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()
    operation: str | None = None
    status: CatalogStatus = CatalogStatus.EXTRACTED


@dataclass(frozen=True, slots=True)
class FormCatalog:
    form_id: str
    tax_year: int
    source_id: str
    source_url: str
    fields: tuple[FormFieldDefinition, ...]

    def validate(self) -> list[str]:
        errors: list[str] = []
        ids = {field.field_id for field in self.fields}
        line_codes = {field.line_code for field in self.fields}
        if len(ids) != len(self.fields):
            errors.append("duplicate form field identifier")
        if len(line_codes) != len(self.fields):
            errors.append("duplicate form line/subfield code")
        for field in self.fields:
            if field.tax_year != self.tax_year:
                errors.append(f"tax-year mismatch: {field.field_id}")
            if field.source_id != self.source_id:
                errors.append(f"source mismatch: {field.field_id}")
            if field.page not in {1, 2}:
                errors.append(f"invalid page number: {field.field_id}")
            if field.operation and not field.dependencies:
                errors.append(f"calculation operation has no dependencies: {field.field_id}")
            if not field.operation and field.dependencies:
                errors.append(f"dependencies have no calculation operation: {field.field_id}")
            for dependency in field.dependencies:
                if dependency not in line_codes:
                    errors.append(f"unknown field dependency {dependency} on {field.field_id}")
        return errors

    def field(self, line_code: str) -> FormFieldDefinition:
        for item in self.fields:
            if item.line_code == line_code:
                return item
        raise KeyError(line_code)


def _field(line: str, label: str, page: int, data_type: FieldDataType = FieldDataType.MONEY,
           *, external: tuple[str, ...] = (), dependencies: tuple[str, ...] = (),
           operation: str | None = None) -> FormFieldDefinition:
    return FormFieldDefinition(
        field_id=f"form1040:2025:line:{line}", form_id="1040", tax_year=2025,
        line_code=line, label=label, page=page, data_type=data_type,
        source_id=FORM1040_2025_SOURCE_ID, external_references=external,
        dependencies=dependencies, operation=operation,
    )


_FIELDS = (
    _field("1a", "Total amount from Form(s) W-2, box 1", 1, external=("Form W-2, box 1",)),
    _field("1b", "Household employee wages not reported on Form(s) W-2", 1),
    _field("1c", "Tip income not reported on line 1a", 1),
    _field("1d", "Medicaid waiver payments not reported on Form(s) W-2", 1),
    _field("1e", "Taxable dependent care benefits", 1, external=("Form 2441, line 26",)),
    _field("1f", "Employer-provided adoption benefits", 1, external=("Form 8839, line 31",)),
    _field("1g", "Wages from Form 8919, line 6", 1, external=("Form 8919, line 6",)),
    _field("1h", "Other earned income", 1),
    _field("1i", "Nontaxable combat pay election", 1),
    _field("1z", "Add lines 1a through 1h", 1, dependencies=("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h"), operation="sum"),
    _field("2a", "Tax-exempt interest", 1),
    _field("2b", "Taxable interest", 1),
    _field("3a", "Qualified dividends", 1),
    _field("3b", "Ordinary dividends", 1),
    _field("3c", "Child's dividends included in line 3a or 3b", 1, FieldDataType.BOOLEAN),
    _field("4a", "IRA distributions", 1),
    _field("4b", "Taxable amount of IRA distributions", 1),
    _field("4c.1", "IRA distribution is a rollover", 1, FieldDataType.BOOLEAN),
    _field("4c.2", "IRA distribution is a qualified charitable distribution", 1, FieldDataType.BOOLEAN),
    _field("4c.3", "Line 4c option 3", 1, FieldDataType.BOOLEAN),
    _field("5a", "Pensions and annuities", 1),
    _field("5b", "Taxable amount of pensions and annuities", 1),
    _field("5c.1", "Pension or annuity is a rollover", 1, FieldDataType.BOOLEAN),
    _field("5c.2", "Pension or annuity is a public safety officer distribution", 1, FieldDataType.BOOLEAN),
    _field("5c.3", "Line 5c option 3", 1, FieldDataType.BOOLEAN),
    _field("6a", "Social security benefits", 1),
    _field("6b", "Taxable amount of social security benefits", 1),
    _field("6c", "Lump-sum election method", 1, FieldDataType.BOOLEAN),
    _field("6d", "Married filing separately and lived apart entire year", 1, FieldDataType.BOOLEAN),
    _field("7a", "Capital gain or (loss)", 1, external=("Schedule D, if required",)),
    _field("7b.1", "Schedule D is not required", 1, FieldDataType.BOOLEAN),
    _field("7b.2", "Includes child's capital gain or loss", 1, FieldDataType.BOOLEAN),
    _field("8", "Additional income from Schedule 1, line 10", 1, external=("Schedule 1, line 10",)),
    _field("9", "Total income", 1, dependencies=("1z", "2b", "3b", "4b", "5b", "6b", "7a", "8"), operation="sum"),
    _field("10", "Adjustments to income from Schedule 1, line 26", 1, external=("Schedule 1, line 26",)),
    _field("11a", "Adjusted gross income", 1, dependencies=("9", "10"), operation="subtract"),
    _field("11b", "Amount from line 11a", 2, dependencies=("11a",), operation="copy"),
    _field("12a-you", "Someone can claim you as a dependent", 2, FieldDataType.BOOLEAN),
    _field("12a-spouse", "Someone can claim your spouse as a dependent", 2, FieldDataType.BOOLEAN),
    _field("12b", "Spouse itemizes on a separate return", 2, FieldDataType.BOOLEAN),
    _field("12c", "You were a dual-status alien", 2, FieldDataType.BOOLEAN),
    _field("12d-you-born", "You were born before January 2, 1961", 2, FieldDataType.BOOLEAN),
    _field("12d-you-blind", "You are blind", 2, FieldDataType.BOOLEAN),
    _field("12d-spouse-born", "Spouse was born before January 2, 1961", 2, FieldDataType.BOOLEAN),
    _field("12d-spouse-blind", "Spouse is blind", 2, FieldDataType.BOOLEAN),
    _field("12e", "Standard deduction or itemized deductions", 2, external=("Schedule A",)),
    _field("13a", "Qualified business income deduction", 2, external=("Form 8995 or Form 8995-A",)),
    _field("13b", "Additional deductions from Schedule 1-A, line 38", 2, external=("Schedule 1-A, line 38",)),
    _field("14", "Add lines 12e, 13a, and 13b", 2, dependencies=("12e", "13a", "13b"), operation="sum"),
    _field("15", "Taxable income", 2, dependencies=("11b", "14"), operation="subtract_floor_zero"),
    _field("16", "Tax", 2),
    _field("16-8814", "Tax includes Form 8814", 2, FieldDataType.BOOLEAN),
    _field("16-4972", "Tax includes Form 4972", 2, FieldDataType.BOOLEAN),
    _field("16-other", "Tax includes another listed form", 2, FieldDataType.BOOLEAN),
    _field("17", "Amount from Schedule 2, line 3", 2, external=("Schedule 2, line 3",)),
    _field("18", "Add lines 16 and 17", 2, dependencies=("16", "17"), operation="sum"),
    _field("19", "Child tax credit or credit for other dependents", 2, external=("Schedule 8812",)),
    _field("20", "Amount from Schedule 3, line 8", 2, external=("Schedule 3, line 8",)),
    _field("21", "Add lines 19 and 20", 2, dependencies=("19", "20"), operation="sum"),
    _field("22", "Subtract line 21 from line 18; enter zero if zero or less", 2, dependencies=("18", "21"), operation="subtract_floor_zero"),
    _field("23", "Other taxes, including self-employment tax", 2, external=("Schedule 2, line 21",)),
    _field("24", "Total tax", 2, dependencies=("22", "23"), operation="sum"),
    _field("25a", "Federal income tax withheld from Form(s) W-2", 2, external=("Forms W-2",)),
    _field("25b", "Federal income tax withheld from Form(s) 1099", 2, external=("Forms 1099",)),
    _field("25c", "Federal income tax withheld from other forms", 2),
    _field("25d", "Add lines 25a through 25c", 2, dependencies=("25a", "25b", "25c"), operation="sum"),
    _field("26", "2025 estimated tax payments and amount applied from 2024 return", 2),
    _field("27a", "Earned income credit", 2),
    _field("27b", "Clergy filing Schedule SE", 2, FieldDataType.BOOLEAN),
    _field("27c", "Do not want to claim the EIC", 2, FieldDataType.BOOLEAN),
    _field("28", "Additional child tax credit", 2, external=("Schedule 8812",)),
    _field("28-no-claim", "Do not want to claim the additional child tax credit", 2, FieldDataType.BOOLEAN),
    _field("29", "American opportunity credit", 2, external=("Form 8863, line 8",)),
    _field("30", "Refundable adoption credit", 2, external=("Form 8839, line 13",)),
    _field("31", "Amount from Schedule 3, line 15", 2, external=("Schedule 3, line 15",)),
    _field("32", "Total other payments and refundable credits", 2, dependencies=("27a", "28", "29", "30", "31"), operation="sum"),
    _field("33", "Total payments", 2, dependencies=("25d", "26", "32"), operation="sum"),
    _field("34", "Amount overpaid", 2, dependencies=("33", "24"), operation="positive_difference"),
    _field("35a", "Amount of line 34 to be refunded", 2),
    _field("35a-form8888", "Form 8888 is attached", 2, FieldDataType.BOOLEAN),
    _field("35b", "Direct deposit routing number", 2, FieldDataType.ROUTING_NUMBER),
    _field("35c-checking", "Direct deposit account is checking", 2, FieldDataType.BOOLEAN),
    _field("35c-savings", "Direct deposit account is savings", 2, FieldDataType.BOOLEAN),
    _field("35d", "Direct deposit account number", 2, FieldDataType.ACCOUNT_NUMBER),
    _field("36", "Amount of line 34 applied to 2026 estimated tax", 2),
    _field("37", "Amount you owe", 2, dependencies=("24", "33"), operation="subtract"),
    _field("38", "Estimated tax penalty", 2),
)

FORM1040_2025 = FormCatalog("1040", 2025, FORM1040_2025_SOURCE_ID, FORM1040_2025_URL, _FIELDS)
