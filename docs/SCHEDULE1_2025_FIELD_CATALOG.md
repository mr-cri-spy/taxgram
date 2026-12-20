# Schedule 1 (Form 1040), 2025 — Extracted Field Catalog

## Authority

Primary source: [IRS Schedule 1 (Form 1040), 2025 PDF](https://www.irs.gov/pub/irs-prior/f1040s1--2025.pdf), a two-page official schedule. The field catalog was extracted from the public IRS PDF and remains unreviewed.

## Coverage

TaxGram models 73 fields across the schedule, including the repeated taxpayer name and SSN header fields:

- Header: 2025 Form 1099-K amounts included in error or personal items sold at a loss.
- Part I — Additional Income: lines 1–10, including alimony date metadata, business/rental/farm references, unemployment repayment indicators, other income sublines 8a–8v and 8z description/amount.
- Part II — Adjustments to Income: lines 11–26, including educator/business/HSA/moving/SE tax/retirement/health insurance/early withdrawal/alimony/IRA/student loan/Archer MSA items and other adjustment sublines 24a–24k and 24z.

The catalog preserves separate data types for money, dates, SSNs, checkboxes and free-text descriptions.

## Printed arithmetic

- Line 9 adds lines 8a through 8z.
- Line 10 combines lines 1 through 7 and 9; the printed form directs the result to Form 1040 line 8.
- Line 25 adds lines 24a through 24z.
- Line 26 adds lines 11 through 23 and 25; the printed form directs the result to Form 1040 line 10.

The graph contains extracted candidate mappings from Schedule 1 line 10 to Form 1040 line 8 and Schedule 1 line 26 to Form 1040 line 10. These are not approved calculation rules.

## Review state

All 73 fields and their relationships are extracted/unreviewed. The source PDF has not yet been retrieved into TaxGram's content-addressed store, hashed and approved through the source-review lifecycle. External forms such as Schedule C, Schedule E, Schedule F, Form 2555, Form 2106, Form 8889, Form 3903 and Schedule SE remain references rather than modeled dependencies.

## Implementation

- Python catalog: src/taxgram/schedule1.py
- API: GET /v1/forms/schedule-1/2025/fields
- UI: Schedule 1 Explorer
- Graph: source-to-field edges, printed arithmetic and cross-form output mappings.
