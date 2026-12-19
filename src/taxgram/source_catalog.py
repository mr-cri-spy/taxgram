"""Explicit, unverified candidate IRS source metadata for the first tax-year slice."""
from datetime import date

from .models import SourceRecord


def candidate_irs_sources_2025() -> tuple[SourceRecord, ...]:
    """Return source candidates documented in the DragData IRS source register.

    Candidates intentionally have no retrieval timestamp or content hash. They cannot
    pass source verification until TaxGram retrieves and hashes the actual documents.
    """
    return (
        SourceRecord(
            source_id="irs:form1040:2025:v1",
            title="Form 1040 (2025)",
            uri="https://www.irs.gov/pub/irs-prior/f1040--2025.pdf",
            category="form",
            tax_years=(2025,),
        ),
        SourceRecord(
            source_id="irs:form1040-instructions:2025:v1",
            title="Instructions for Form 1040 (2025)",
            uri="https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",
            category="instructions",
            tax_years=(2025,),
            publication_date=date(2026, 2, 26),
        ),
    )
