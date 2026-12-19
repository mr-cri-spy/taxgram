"""Extracted Schedule D (Form 1040) 2025 field catalog.

Source: IRS Schedule D (2025), https://www.irs.gov/pub/irs-prior/f1040sd--2025.pdf.
Fields, worksheet inputs and printed arithmetic remain extracted candidates, not reviewed tax rules.
"""
from __future__ import annotations

from .forms import CatalogStatus, FieldDataType, FormCatalog, FormFieldDefinition

SCHEDULED_SOURCE_ID = "irs:schedule-d:2025:v1"
SCHEDULED_URL = "https://www.irs.gov/pub/irs-prior/f1040sd--2025.pdf"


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
        field_id=f"scheduled:2025:line:{line}",
        form_id="1040-SD",
        tax_year=2025,
        line_code=line,
        label=label,
        page=page,
        data_type=data_type,
        source_id=SCHEDULED_SOURCE_ID,
        external_references=external,
        dependencies=dependencies,
        operation=operation,
        status=CatalogStatus.EXTRACTED,
    )


_FIELDS = (
    _field("qof_disposition", "Disposed of an investment in a qualified opportunity fund during the tax year", 1, FieldDataType.BOOLEAN),
    _field("1a.proceeds", "Short-term transactions with basis reported to IRS: proceeds", 1),
    _field("1a.cost_basis", "Short-term transactions with basis reported to IRS: cost or other basis", 1),
    _field("1a.adjustments", "Short-term transactions with basis reported to IRS: adjustments", 1),
    _field("1a.gain_loss", "Short-term transactions with basis reported to IRS: gain or loss", 1, dependencies=("1a.proceeds", "1a.cost_basis", "1a.adjustments"), operation="proceeds_minus_basis_plus_adjustments"),
    _field("1b.proceeds", "Form 8949 short-term Box A or Box G transactions: proceeds", 1, external=("Form 8949 Part I, Box A or G",)),
    _field("1b.cost_basis", "Form 8949 short-term Box A or Box G transactions: cost or other basis", 1),
    _field("1b.adjustments", "Form 8949 short-term Box A or Box G transactions: adjustments", 1),
    _field("1b.gain_loss", "Form 8949 short-term Box A or Box G transactions: gain or loss", 1, dependencies=("1b.proceeds", "1b.cost_basis", "1b.adjustments"), operation="proceeds_minus_basis_plus_adjustments"),
    _field("2.proceeds", "Form 8949 short-term Box B or Box H transactions: proceeds", 1, external=("Form 8949 Part I, Box B or H",)),
    _field("2.cost_basis", "Form 8949 short-term Box B or Box H transactions: cost or other basis", 1),
    _field("2.adjustments", "Form 8949 short-term Box B or Box H transactions: adjustments", 1),
    _field("2.gain_loss", "Form 8949 short-term Box B or Box H transactions: gain or loss", 1, dependencies=("2.proceeds", "2.cost_basis", "2.adjustments"), operation="proceeds_minus_basis_plus_adjustments"),
    _field("3.proceeds", "Form 8949 short-term Box C or Box I transactions: proceeds", 1, external=("Form 8949 Part I, Box C or I",)),
    _field("3.cost_basis", "Form 8949 short-term Box C or Box I transactions: cost or other basis", 1),
    _field("3.adjustments", "Form 8949 short-term Box C or Box I transactions: adjustments", 1),
    _field("3.gain_loss", "Form 8949 short-term Box C or Box I transactions: gain or loss", 1, dependencies=("3.proceeds", "3.cost_basis", "3.adjustments"), operation="proceeds_minus_basis_plus_adjustments"),
    _field("4", "Short-term gain from Form 6252 and short-term gain or loss from Forms 4684, 6781 and 8824", 1, external=("Forms 6252, 4684, 6781 and 8824",)),
    _field("5", "Net short-term gain or loss from partnerships, S corporations, estates and trusts", 1, external=("Schedule(s) K-1",)),
    _field("6", "Short-term capital loss carryover", 1, external=("Capital Loss Carryover Worksheet",)),
    _field("7", "Net short-term capital gain or loss; combine lines 1a through 6", 1, dependencies=("1a.gain_loss", "1b.gain_loss", "2.gain_loss", "3.gain_loss", "4", "5", "6"), operation="sum"),
    _field("8a.proceeds", "Long-term transactions with basis reported to IRS: proceeds", 1),
    _field("8a.cost_basis", "Long-term transactions with basis reported to IRS: cost or other basis", 1),
    _field("8a.adjustments", "Long-term transactions with basis reported to IRS: adjustments", 1),
    _field("8a.gain_loss", "Long-term transactions with basis reported to IRS: gain or loss", 1, dependencies=("8a.proceeds", "8a.cost_basis", "8a.adjustments"), operation="proceeds_minus_basis_plus_adjustments"),
    _field("8b.proceeds", "Form 8949 long-term Box D or Box J transactions: proceeds", 1, external=("Form 8949 Part II, Box D or J",)),
    _field("8b.cost_basis", "Form 8949 long-term Box D or Box J transactions: cost or other basis", 1),
    _field("8b.adjustments", "Form 8949 long-term Box D or Box J transactions: adjustments", 1),
    _field("8b.gain_loss", "Form 8949 long-term Box D or Box J transactions: gain or loss", 1, dependencies=("8b.proceeds", "8b.cost_basis", "8b.adjustments"), operation="proceeds_minus_basis_plus_adjustments"),
    _field("9.proceeds", "Form 8949 long-term Box E or Box K transactions: proceeds", 1, external=("Form 8949 Part II, Box E or K",)),
    _field("9.cost_basis", "Form 8949 long-term Box E or Box K transactions: cost or other basis", 1),
    _field("9.adjustments", "Form 8949 long-term Box E or Box K transactions: adjustments", 1),
    _field("9.gain_loss", "Form 8949 long-term Box E or Box K transactions: gain or loss", 1, dependencies=("9.proceeds", "9.cost_basis", "9.adjustments"), operation="proceeds_minus_basis_plus_adjustments"),
    _field("10.proceeds", "Form 8949 long-term Box F or Box L transactions: proceeds", 1, external=("Form 8949 Part II, Box F or L",)),
    _field("10.cost_basis", "Form 8949 long-term Box F or Box L transactions: cost or other basis", 1),
    _field("10.adjustments", "Form 8949 long-term Box F or Box L transactions: adjustments", 1),
    _field("10.gain_loss", "Form 8949 long-term Box F or Box L transactions: gain or loss", 1, dependencies=("10.proceeds", "10.cost_basis", "10.adjustments"), operation="proceeds_minus_basis_plus_adjustments"),
    _field("11", "Gain from Form 4797 and long-term gains/losses from Forms 2439, 6252, 4684, 6781 and 8824", 1, external=("Forms 4797, 2439, 6252, 4684, 6781 and 8824",)),
    _field("12", "Net long-term gain or loss from partnerships, S corporations, estates and trusts", 1, external=("Schedule(s) K-1",)),
    _field("13", "Capital gain distributions", 1),
    _field("14", "Long-term capital loss carryover", 1, external=("Capital Loss Carryover Worksheet",)),
    _field("15", "Net long-term capital gain or loss; combine lines 8a through 14", 1, dependencies=("8a.gain_loss", "8b.gain_loss", "9.gain_loss", "10.gain_loss", "11", "12", "13", "14"), operation="sum"),
    _field("16", "Combine lines 7 and 15", 2, dependencies=("7", "15"), operation="sum"),
    _field("17", "Lines 15 and 16 are both gains", 2, FieldDataType.BOOLEAN),
    _field("18", "28% rate gain from worksheet", 2, external=("28% Rate Gain Worksheet",)),
    _field("19", "Unrecaptured section 1250 gain from worksheet", 2, external=("Unrecaptured Section 1250 Gain Worksheet",)),
    _field("20", "Lines 18 and 19 are both zero or blank and Form 4952 is not being filed", 2, FieldDataType.BOOLEAN, external=("Form 4952",)),
    _field("21", "Deductible net capital loss; smaller of loss on line 16 or $3,000 ($1,500 MFS)", 2, dependencies=("16",), operation="min_loss_limit_3000_or_1500_mfs"),
    _field("22", "Qualified dividends reported on Form 1040 line 3a", 2, FieldDataType.BOOLEAN, external=("Form 1040, line 3a",)),
)

SCHEDULED_2025 = FormCatalog("1040-SD", 2025, SCHEDULED_SOURCE_ID, SCHEDULED_URL, _FIELDS)

if errors := SCHEDULED_2025.validate():
    raise ValueError(f"invalid extracted Schedule D catalog: {errors}")
