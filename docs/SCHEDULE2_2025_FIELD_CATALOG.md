# Schedule 2 (Form 1040), 2025 — Extracted Field Catalog

**Official source:** [IRS Schedule 2 (2025)](https://www.irs.gov/pub/irs-prior/f1040s2--2025.pdf)  
**Source ID:** `irs:schedule2:2025:v1`  
**API:** `GET /v1/forms/schedule-2/2025/fields`  
**Status:** Extracted candidate; not human-reviewed.

## Coverage

The catalog contains 62 typed fields across both pages, including the repeated taxpayer name and SSN header fields and reserved line 10:

- Part I — Tax: excess advance premium tax credit repayment, clean-vehicle credit repayments, Form 4255 recapture/excess payment indicators, other additions, alternative minimum tax and line 3 total.
- Part II — Other Taxes: self-employment tax and exemption indicators, unreported-tip/payroll taxes, tax-favored account taxes, household employment taxes, Additional Medicare Tax, net investment income tax, installment-sale interest, low-income housing credit recapture and other additional taxes.
- Line 17 recapture/other-tax entries include description and amount fields where the printed form requests them.
- Checkboxes and descriptive fields are modeled separately from money amounts.

## Printed arithmetic and Form 1040 destinations

| Schedule 2 line | Printed operation | Form 1040 destination |
|---|---|---|
| 1z | Add lines 1a through 1y | — |
| 3 | Add lines 1z and 2 | Line 17 |
| 7 | Add lines 5 and 6 | — |
| 18 | Add lines 17a through 17z | — |
| 21 | Add lines 4, 7 through 16, 18 and 19 | Line 23 |

Line 10 is printed as “Reserved for future use.” It is cataloged for form fidelity but is not a numeric input to line 21. Line 20 (Section 965 net tax liability installment) is modeled as a separate field and is not included in line 21's printed list of inputs.

## Trust and limitations

All fields and relationships remain extracted/unreviewed. This catalog does not calculate AMT, self-employment tax, NIIT, Additional Medicare Tax, credit recaptures or any other tax liability. Those calculations require their own official supporting forms, reviewed rules, taxpayer facts and deterministic regression-tested implementations.
