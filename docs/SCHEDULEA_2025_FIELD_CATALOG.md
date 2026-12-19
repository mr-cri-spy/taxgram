# Schedule A (Form 1040), 2025 — Extracted Field Catalog

**Official source:** [IRS Schedule A (2025)](https://www.irs.gov/pub/irs-prior/f1040sa--2025.pdf)  
**Source ID:** `irs:schedule-a:2025:v1`  
**API:** `GET /v1/forms/schedule-a/2025/fields`  
**Status:** Extracted candidate; not human-reviewed.

## Coverage

The catalog contains 29 typed fields on the one-page schedule:

- Medical and dental expenses, AGI input and the 7.5% floor.
- State and local income/sales taxes, real estate taxes, personal property taxes, the 2025 SALT cap and other taxes.
- Home mortgage interest, points, investment interest and the required loan-use checkbox.
- Cash gifts, noncash gifts, charitable carryovers and disaster casualty/theft losses.
- Other itemized deductions and the election to itemize even when below the standard deduction.
- Description, election and reserved-line fields are modeled separately from money amounts.

## Printed arithmetic and Form 1040 lineage

| Schedule A line | Printed operation | Form 1040 destination |
|---|---|---|
| 3 | Multiply AGI by 7.5% | — |
| 4 | Subtract line 3 from line 1, floor at zero | — |
| 5d | Add lines 5a through 5c | — |
| 5e | Apply the SALT cap and applicable income phaseout | — |
| 7 | Add lines 5e and 6 | — |
| 8e | Add lines 8a through 8c | — |
| 10 | Add lines 8e and 9 | — |
| 14 | Add lines 11 through 13 | — |
| 17 | Add the category totals for lines 4 through 16 | Line 12e |

Form 1040 line 11b supplies Schedule A line 2. The graph records that input lineage and the Schedule A line 17 output mapping.

## Trust and limitations

All fields and edges remain extracted/unreviewed. The SALT cap/phaseout, mortgage-interest limitations, charitable contribution limits, disaster-loss restrictions and eligibility rules are not executed by this catalog. Those require reviewed instructions, source-backed facts and deterministic tests.
