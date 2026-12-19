# Schedule 1-A (Form 1040), 2025 — Extracted Field Catalog

**Official source:** [IRS Schedule 1-A (2025)](https://www.irs.gov/pub/irs-prior/f1040s1a--2025.pdf)  
**Source ID:** `irs:schedule1a:2025:v1`  
**API:** `GET /v1/forms/schedule-1a/2025/fields`  
**Status:** Extracted candidate; not human-reviewed.

## Coverage

The catalog contains 52 typed fields across the two-page schedule:

- Part I — Modified adjusted gross income: lines 1–3, including the Form 1040 and foreign-income inputs.
- Part II — No Tax on Tips: lines 4a–13.
- Part III — No Tax on Overtime: lines 14a–21.
- Part IV — No Tax on Car Loan Interest: vehicle identifiers and interest columns for up to two vehicles, lines 22–30.
- Part V — Enhanced Deduction for Seniors: lines 31–37.
- Part VI — Total Additional Deductions: line 38.

Vehicle VINs and interest amounts are represented as separate typed fields. Conditional/phaseout lines are labeled as extracted operations, not executable tax-law determinations.

## Printed calculation structure

The catalog captures the form's arithmetic dependencies for MAGI, qualified tips, overtime, vehicle-loan interest, the senior deduction and total additional deductions. It records caps, thresholds, floor/ceiling rounding and conditional phaseout labels where the printed form directs them. Filing status, age, valid SSN, occupation qualification and detailed instructions remain required inputs/rules and are not inferred by the catalog.

## Cross-form lineage

- Form 1040 line 11b supplies Schedule 1-A line 1 (`INPUTS_FROM` candidate edge).
- Schedule 1-A line 38 populates Form 1040 line 13b (`POPULATES_FIELD` candidate edge).

## Trust and limitations

All fields and edges remain extracted/unreviewed. This model does not decide eligibility for tips, overtime, vehicle-loan interest or the senior deduction. It does not implement the detailed statutory limitations or filing-status rules. Only reviewed rules and independently tested deterministic calculation code may drive a tax return.
