# Schedule B (Form 1040), 2025 — Extracted Field Catalog

**Official source:** [IRS Schedule B (2025)](https://www.irs.gov/pub/irs-prior/f1040sb--2025.pdf)  
**Source ID:** `irs:schedule-b:2025:v1`  
**API:** `GET /v1/forms/schedule-b/2025/fields`  
**Status:** Extracted candidate; not human-reviewed.

## Coverage

The catalog contains 12 typed fields:

- Part I — Interest: repeatable payer-name/amount entry schema, total interest, excludable eligible U.S. savings-bond interest and taxable interest.
- Part II — Ordinary Dividends: repeatable payer-name/amount entry schema and total ordinary dividends.
- Part III — Foreign Accounts and Trusts: foreign financial account indicator, FBAR filing indicator, country names and foreign trust distribution/grantor/transferor indicator.
- Payer names and amounts are separate typed fields; the payer-entry fields are intended to support repeated source records.

## Printed arithmetic and Form 1040 lineage

| Schedule B line | Printed operation | Form 1040 destination |
|---|---|---|
| 2 | Add payer amounts from line 1 | — |
| 4 | Subtract excludable interest on line 3 from line 2 | Line 2b |
| 6 | Add payer amounts from line 5 | Line 3b |

## Trust and limitations

All fields and relationships remain extracted/unreviewed. This catalog does not calculate taxable interest from original issue discount, tax-exempt interest, foreign tax, or complex nominee/beneficial-owner reporting. FBAR and Form 8938 obligations require separate legal thresholds, account aggregation and review; the checkbox answers do not determine filing obligations.
