# Schedule 3 (Form 1040), 2025 — Extracted Field Catalog

**Official source:** [IRS Schedule 3 (2025)](https://www.irs.gov/pub/irs-prior/f1040s3--2025.pdf)  
**Source ID:** `irs:schedule3:2025:v1`  
**API:** `GET /v1/forms/schedule-3/2025/fields`  
**Status:** Extracted candidate; not human-reviewed.

## Coverage

The catalog contains 35 typed fields on the one-page schedule:

- Part I — Nonrefundable Credits: foreign tax, child/dependent care, education, retirement savings, residential clean energy, home improvement and other nonrefundable credits.
- Part II — Other Payments and Refundable Credits: net premium tax credit, extension payments, excess Social Security/RRTA withholding, fuel tax credit, other refundable credits and deferred section 965 amount.
- Free-text descriptions and amounts are modeled separately for the two “other credits” lines.
- Reserved line 6e is retained as a non-calculation metadata field.

## Printed arithmetic and Form 1040 destinations

| Schedule 3 line | Printed operation | Form 1040 destination |
|---|---|---|
| 7 | Add lines 6a through 6z | — |
| 8 | Add lines 1 through 4, 5a, 5b and 7 | Line 20 |
| 14 | Add lines 13a through 13z | — |
| 15 | Add lines 9 through 12 and 14 | Line 31 |

The graph represents these as candidate `CALCULATED_FROM` and `POPULATES_FIELD` relationships with source provenance.

## Trust and limitations

All fields and edges remain extracted/unreviewed. This catalog does not determine eligibility for credits, compute credit limits or refundable amounts, or implement the supporting forms. It is a source-layout model only; reviewed tax rules and deterministic calculation implementations are still required.
