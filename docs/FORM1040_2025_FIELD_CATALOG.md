# Form 1040 (2025) — Extracted Field Catalog

## Authority and scope

Primary source: [IRS Form 1040 (2025), PDF](https://www.irs.gov/pub/irs-prior/f1040--2025.pdf), a two-page official form. Supplemental line instructions: [IRS Instructions for Form 1040 (2025)](https://www.irs.gov/instructions/i1040gi).

TaxGram extracted 87 line-level fields from the form's income, AGI, deduction, tax, credit, payment, refund and amount-owed sections. Each field retains its tax year, page, official line code, label, data type and source identifier.

The 181-field inventory now includes identity, address, filing status, digital-asset responses, four dependent columns, third-party designee, signature and paid-preparer fields, and it splits visible checkbox/option subfields where the form presents separate choices (including lines 3c, 4c, 5c, 7b, 12a, 12d, 16, 28 and 35). It is not the entire taxpayer identity, address, filing-status, dependent-grid, third-party-designee, signature or paid-preparer data model. Those sections require separate field modeling and validation.

## On-form dependencies extracted

The following arithmetic dependencies are explicitly stated on the form and are represented in the catalog:

| Target line | Printed instruction | Dependency operation |
|---|---|---|
| 1z | Add lines 1a through 1h | Sum |
| 9 | Add lines 1z, 2b, 3b, 4b, 5b, 6b, 7a and 8 | Sum |
| 11a | Subtract line 10 from line 9 | Subtract |
| 11b | Amount from line 11a | Copy |
| 14 | Add lines 12e, 13a and 13b | Sum |
| 15 | Subtract line 14 from line 11b; if zero or less, enter zero | Subtract with zero floor |
| 18 | Add lines 16 and 17 | Sum |
| 21 | Add lines 19 and 20 | Sum |
| 22 | Subtract line 21 from line 18; if zero or less, enter zero | Subtract with zero floor |
| 24 | Add lines 22 and 23 | Sum |
| 25d | Add lines 25a through 25c | Sum |
| 32 | Add lines 27a, 28, 29, 30 and 31 | Sum |
| 33 | Add lines 25d, 26 and 32 | Sum |
| 34 | If line 33 is more than line 24, subtract line 24 from line 33 | Positive difference |
| 37 | Subtract line 33 from line 24 | Subtract |

These are extracted form relationships, not yet approved calculation specifications. They do not define all eligibility rules, tax-table logic, schedule computations, rounding rules or edge cases.

## Cross-form references

Where the form explicitly references another document, TaxGram records that reference as external rather than inventing a graph node or dependency. Examples include W-2 box 1, Form 2441 line 26, Form 8839 line 31, Form 8919 line 6, Schedule 1 lines 10 and 26, Schedule A, Forms 8995/8995-A, Schedule 1-A line 38, Schedule 2 lines 3 and 21, Schedule 8812, Schedule 3 lines 8 and 15, Form 8863 line 8 and Form 8839 line 13.

Those schedules and forms must be ingested and modeled before their dependencies can be traversed or executed.

## Review state

The catalog status is `extracted_not_reviewed`. It references the official IRS form URL and page/line positions, but the source PDF has not yet been retrieved into TaxGram's content-addressed store, hashed and approved through the source-review lifecycle. No field dependency is represented as legally reviewed or calculation-ready.

## Implementation

- Python catalog: `src/taxgram/forms.py`
- API: `GET /v1/forms/1040/2025/fields`
- UI: Form 1040 Explorer
- Validation: unique field IDs, tax-year consistency, source consistency, page bounds and internal dependency references.
