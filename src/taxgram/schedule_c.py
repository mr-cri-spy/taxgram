"""Extracted Schedule C (Form 1040) 2025 field catalog.

Source: IRS Schedule C (2025), https://www.irs.gov/pub/irs-prior/f1040sc--2025.pdf.
This layout catalog is not an approved tax rule or calculation implementation.
"""
from __future__ import annotations

from .forms import CatalogStatus, FieldDataType, FormCatalog, FormFieldDefinition

SCHEDULEC_SOURCE_ID = "irs:schedule-c:2025:v1"
SCHEDULEC_URL = "https://www.irs.gov/pub/irs-prior/f1040sc--2025.pdf"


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
        field_id=f"schedulec:2025:line:{line}",
        form_id="1040-SC",
        tax_year=2025,
        line_code=line,
        label=label,
        page=page,
        data_type=data_type,
        source_id=SCHEDULEC_SOURCE_ID,
        external_references=external,
        dependencies=dependencies,
        operation=operation,
        status=CatalogStatus.EXTRACTED,
    )


_FIELDS = (
    _field("A", "Principal business or profession, including product or service", 1, FieldDataType.TEXT),
    _field("B", "Business activity code from instructions", 1, FieldDataType.TEXT),
    _field("C", "Business name", 1, FieldDataType.TEXT),
    _field("D", "Employer identification number (EIN)", 1, FieldDataType.TEXT),
    _field("E", "Business address", 1, FieldDataType.TEXT),
    _field("F", "Accounting method: cash, accrual, or other", 1, FieldDataType.TEXT),
    _field("G", "Materially participated in operation of business during 2025", 1, FieldDataType.BOOLEAN),
    _field("H", "Started or acquired this business during 2025", 1, FieldDataType.BOOLEAN),
    _field("I", "Made payments requiring Form 1099 filing during 2025", 1, FieldDataType.BOOLEAN),
    _field("J", "Filed or will file required Forms 1099", 1, FieldDataType.BOOLEAN),
    _field("1", "Gross receipts or sales", 1),
    _field("1.statutory_employee", "Income reported on Form W-2 with statutory employee box checked", 1, FieldDataType.BOOLEAN),
    _field("2", "Returns and allowances", 1),
    _field("3", "Subtract line 2 from line 1", 1, dependencies=("1", "2"), operation="subtract"),
    _field("4", "Cost of goods sold from line 42", 1, dependencies=("42",), operation="copy"),
    _field("5", "Gross profit; subtract line 4 from line 3", 1, dependencies=("3", "4"), operation="subtract"),
    _field("6", "Other income, including fuel tax credits or refunds", 1),
    _field("7", "Gross income; add lines 5 and 6", 1, dependencies=("5", "6"), operation="sum"),
    _field("8", "Advertising", 1),
    _field("9", "Car and truck expenses", 1),
    _field("10", "Commissions and fees", 1),
    _field("11", "Contract labor", 1),
    _field("12", "Depletion", 1),
    _field("13", "Depreciation and section 179 expense deduction", 1, external=("Form 4562, when required",)),
    _field("14", "Employee benefit programs", 1),
    _field("15", "Insurance other than health insurance", 1),
    _field("16a", "Mortgage interest paid to banks and other financial institutions", 1),
    _field("16b", "Other business interest", 1),
    _field("17", "Legal and professional services", 1),
    _field("18", "Office expense", 1),
    _field("19", "Pension and profit-sharing plans", 1),
    _field("20a", "Rent or lease: vehicles, machinery and equipment", 1),
    _field("20b", "Rent or lease: other business property", 1),
    _field("21", "Repairs and maintenance", 1),
    _field("22", "Supplies not included in Part III", 1),
    _field("23", "Taxes and licenses", 1),
    _field("24a", "Travel", 1),
    _field("24b", "Deductible business meals", 1),
    _field("25", "Utilities", 1),
    _field("26", "Wages less employment credits", 1),
    _field("27a", "Energy efficient commercial buildings deduction", 1, external=("Form 7205",)),
    _field("27b", "Other expenses from line 48", 1, dependencies=("48",), operation="copy"),
    _field("28", "Total expenses before business use of home; add lines 8 through 27b", 1, dependencies=(
        "8", "9", "10", "11", "12", "13", "14", "15", "16a", "16b", "17", "18", "19",
        "20a", "20b", "21", "22", "23", "24a", "24b", "25", "26", "27a", "27b",
    ), operation="sum"),
    _field("29", "Tentative profit or loss; subtract line 28 from line 7", 1, dependencies=("7", "28"), operation="subtract"),
    _field("30", "Expenses for business use of home", 1, external=("Form 8829, unless using simplified method",)),
    _field("30a", "Total square footage of home for simplified home office method", 1, FieldDataType.NUMBER),
    _field("30b", "Square footage of home used for business for simplified method", 1, FieldDataType.NUMBER),
    _field("31", "Net profit or loss; subtract line 30 from line 29", 1, dependencies=("29", "30"), operation="subtract", external=("Schedule 1 line 3 and Schedule SE line 2 when applicable",)),
    _field("32a", "All investment in this activity is at risk", 1, FieldDataType.BOOLEAN),
    _field("32b", "Some investment in this activity is not at risk", 1, FieldDataType.BOOLEAN, external=("Form 6198, when required",)),
    _field("33a", "Inventory valuation method: cost", 2, FieldDataType.BOOLEAN),
    _field("33b", "Inventory valuation method: lower of cost or market", 2, FieldDataType.BOOLEAN),
    _field("33c", "Inventory valuation method: other", 2, FieldDataType.BOOLEAN),
    _field("34", "Changed method for determining inventory quantities, costs or valuations", 2, FieldDataType.BOOLEAN),
    _field("35", "Inventory at beginning of year", 2),
    _field("36", "Purchases less cost of items withdrawn for personal use", 2),
    _field("37", "Cost of labor; exclude amounts paid to proprietor", 2),
    _field("38", "Materials and supplies", 2),
    _field("39", "Other costs", 2),
    _field("40", "Add lines 35 through 39", 2, dependencies=("35", "36", "37", "38", "39"), operation="sum"),
    _field("41", "Inventory at end of year", 2),
    _field("42", "Cost of goods sold; subtract line 41 from line 40 and enter on line 4", 2, dependencies=("40", "41"), operation="subtract"),
    _field("43", "Date vehicle was placed in service for business purposes", 2, FieldDataType.DATE),
    _field("44a", "Total vehicle miles driven for business", 2, FieldDataType.MILES),
    _field("44b", "Total vehicle miles driven commuting", 2, FieldDataType.MILES),
    _field("44c", "Total vehicle miles driven for other purposes", 2, FieldDataType.MILES),
    _field("45", "Vehicle available for personal use during off-duty hours", 2, FieldDataType.BOOLEAN),
    _field("46", "Another vehicle available for personal use by taxpayer or spouse", 2, FieldDataType.BOOLEAN),
    _field("47a", "Evidence exists to support vehicle deduction", 2, FieldDataType.BOOLEAN),
    _field("47b", "Vehicle deduction evidence is written", 2, FieldDataType.BOOLEAN),
    _field("48", "Total other business expenses; enter on line 27b", 2),
)

SCHEDULEC_2025 = FormCatalog("1040-SC", 2025, SCHEDULEC_SOURCE_ID, SCHEDULEC_URL, _FIELDS)

if errors := SCHEDULEC_2025.validate():
    raise ValueError(f"invalid extracted Schedule C catalog: {errors}")
