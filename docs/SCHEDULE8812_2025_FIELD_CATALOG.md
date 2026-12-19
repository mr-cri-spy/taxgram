# Schedule 8812 (Form 1040), 2025 — Extracted Field Catalog

**Official source:** [IRS Schedule 8812 (2025)](https://www.irs.gov/pub/irs-prior/f1040s8--2025.pdf)  
**Source ID:** `irs:schedule-8812:2025:v1`  
**API:** `GET /v1/forms/schedule-8812/2025/fields`  
**Status:** Extracted candidate; not human-reviewed.

## Coverage

The catalog contains 33 typed fields across both pages:

- Part I — Child Tax Credit and Credit for Other Dependents: modified AGI inputs, qualifying-child and other-dependent counts, per-dependent credit amounts, filing-status thresholds, phaseout arithmetic, credit-limit worksheet output and nonrefundable credit total.
- Part II-A — Additional Child Tax Credit: remaining child credit, qualifying-child amount, earned income, combat pay, payroll-tax inputs and additional child tax credit worksheet.
- Part II-B — Additional Child Tax Credit: withheld payroll taxes, Schedule 1/Schedule 2 amounts, prior refundable child credit amount and final refundable credit.
- Reserved line 15, eligibility indicator and dependent counts use separate typed fields.

## Printed arithmetic and Form 1040 lineage

| Schedule 8812 line | Printed operation | Form 1040 destination |
|---|---|---|
| 3 | Add line 1 and specified modified AGI adjustments | — |
| 5 / 7 | Qualifying-child and other-dependent counts times printed per-person amounts | — |
| 8 | Add lines 5 and 7 | — |
| 10 / 11 | Apply filing-status threshold, $1,000 ceiling and 5% phaseout | — |
| 12 / 13 / 14 | Apply credit limit worksheet; smaller of available credit and limit | Line 19 |
| 16a–20 | Compute remaining credit and earned-income-based amount | — |
| 21–26 | Compare payroll-tax and earned-income amounts | — |
| 27 | Smaller of lines 17 and 26 | Line 28 |

Cross-form inputs are represented from Form 1040 line 11a, Schedule 1 line 15, Schedule 2 lines 5/6/13, Form 1040 line 27a and Schedule 3 line 11. These edges remain extracted candidates.

## Trust and limitations

All fields and edges remain extracted/unreviewed. The catalog does not decide qualifying-child/other-dependent eligibility, residency, relationship, age, SSN validity, phaseout rules, credit limits, earned income or payroll tax eligibility. It does not calculate either credit. Those decisions require reviewed instructions and deterministic rule implementations.
