"""Explicit, unverified candidate IRS source metadata for the 2025 Form 1040 family.

URLs are based on the IRS prior-year PDF directory. Candidate metadata is not evidence
that TaxGram has downloaded, hashed, extracted or reviewed a source document.
"""
from datetime import date

from .models import SourceRecord


def candidate_irs_sources_2025() -> tuple[SourceRecord, ...]:
    """Return official 2025 Form 1040 and core supporting schedule candidates."""
    candidates = (
        ("irs:form1040:2025:v1", "Form 1040 (2025)", "f1040--2025.pdf", "form"),
        ("irs:form1040-instructions:2025:v1", "Instructions for Form 1040 (2025)", "i1040gi--2025.pdf", "instructions"),
        ("irs:schedule1:2025:v1", "Schedule 1 (Form 1040), Additional Income and Adjustments to Income (2025)", "f1040s1--2025.pdf", "schedule"),
        ("irs:schedule1a:2025:v1", "Schedule 1-A (Form 1040), Additional Deductions (2025)", "f1040s1a--2025.pdf", "schedule"),
        ("irs:schedule2:2025:v1", "Schedule 2 (Form 1040), Additional Taxes (2025)", "f1040s2--2025.pdf", "schedule"),
        ("irs:schedule3:2025:v1", "Schedule 3 (Form 1040), Additional Credits and Payments (2025)", "f1040s3--2025.pdf", "schedule"),
        ("irs:schedule-a:2025:v1", "Schedule A (Form 1040), Itemized Deductions (2025)", "f1040sa--2025.pdf", "schedule"),
        ("irs:schedule-b:2025:v1", "Schedule B (Form 1040), Interest and Ordinary Dividends (2025)", "f1040sb--2025.pdf", "schedule"),
        ("irs:schedule-c:2025:v1", "Schedule C (Form 1040), Profit or Loss From Business (2025)", "f1040sc--2025.pdf", "schedule"),
        ("irs:schedule-d:2025:v1", "Schedule D (Form 1040), Capital Gains and Losses (2025)", "f1040sd--2025.pdf", "schedule"),
        ("irs:schedule-e:2025:v1", "Schedule E (Form 1040), Supplemental Income and Loss (2025)", "f1040se--2025.pdf", "schedule"),
        ("irs:schedule-se:2025:v1", "Schedule SE (Form 1040), Self-Employment Tax (2025)", "f1040sse--2025.pdf", "schedule"),
        ("irs:schedule-f:2025:v1", "Schedule F (Form 1040), Profit or Loss From Farming (2025)", "f1040sf--2025.pdf", "schedule"),
        ("irs:schedule-8812:2025:v1", "Schedule 8812 (Form 1040), Credits for Qualifying Children and Other Dependents (2025)", "f1040s8--2025.pdf", "schedule"),
    )
    return tuple(
        SourceRecord(
            source_id=source_id,
            title=title,
            uri=f"https://www.irs.gov/pub/irs-prior/{filename}",
            category=category,
            tax_years=(2025,),
            publication_date=date(2026, 2, 26) if category == "instructions" else None,
        )
        for source_id, title, filename, category in candidates
    )
