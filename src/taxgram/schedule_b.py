"""Extracted Schedule B (Form 1040) 2025 field catalog.

Source: IRS Schedule B (2025), https://www.irs.gov/pub/irs-prior/f1040sb--2025.pdf.
Payer rows are repeatable evidence entries; this catalog defines their line-level schema.
"""
from __future__ import annotations

from .forms import CatalogStatus, FieldDataType, FormCatalog, FormFieldDefinition

SCHEDULEB_SOURCE_ID = "irs:schedule-b:2025:v1"
SCHEDULEB_URL = "https://www.irs.gov/pub/irs-prior/f1040sb--2025.pdf"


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
        field_id=f"scheduleb:2025:line:{line}",
        form_id="1040-SB",
        tax_year=2025,
        line_code=line,
        label=label,
        page=1,
        data_type=data_type,
        source_id=SCHEDULEB_SOURCE_ID,
        external_references=external,
        dependencies=dependencies,
        operation=operation,
        status=CatalogStatus.EXTRACTED,
    )


_FIELDS = (
    _field("1.payer_name", "Interest payer name; repeatable payer entry", FieldDataType.TEXT),
    _field("1.payer_amount", "Interest amount for payer entry"),
    _field("2", "Total interest; add amounts on line 1", dependencies=("1.payer_amount",), operation="sum_repeatable_payer_entries"),
    _field("3", "Excludable interest on eligible Series EE and I U.S. savings bonds", external=("Form 8815",)),
    _field("4", "Taxable interest; subtract line 3 from line 2 and report on Form 1040 line 2b", dependencies=("2", "3"), operation="subtract"),
    _field("5.payer_name", "Ordinary dividend payer name; repeatable payer entry", FieldDataType.TEXT),
    _field("5.payer_amount", "Ordinary dividend amount for payer entry"),
    _field("6", "Total ordinary dividends; add amounts on line 5 and report on Form 1040 line 3b", dependencies=("5.payer_amount",), operation="sum_repeatable_payer_entries"),
    _field("7a.foreign_account", "Had a financial interest in or signature authority over a foreign financial account", FieldDataType.BOOLEAN),
    _field("7a.fbar_required", "Required to file FinCEN Form 114 (FBAR)", FieldDataType.BOOLEAN, external=("FinCEN Form 114",)),
    _field("7b.countries", "Foreign countries where financial accounts are located", FieldDataType.TEXT),
    _field("8.foreign_trust", "Received a distribution from, or was grantor or transferor to, a foreign trust", FieldDataType.BOOLEAN, external=("Form 3520",)),
)

SCHEDULEB_2025 = FormCatalog("1040-SB", 2025, SCHEDULEB_SOURCE_ID, SCHEDULEB_URL, _FIELDS)

if errors := SCHEDULEB_2025.validate():
    raise ValueError(f"invalid extracted Schedule B catalog: {errors}")
