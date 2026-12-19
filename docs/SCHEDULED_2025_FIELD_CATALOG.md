# Schedule D (Form 1040), 2025 — Extracted Field Catalog

**Official source:** [IRS Schedule D (2025)](https://www.irs.gov/pub/irs-prior/f1040sd--2025.pdf)  
**Source ID:** `irs:schedule-d:2025:v1`  
**API:** `GET /v1/forms/schedule-d/2025/fields`  
**Status:** Extracted candidate; not human-reviewed.

## Coverage

The catalog contains 49 typed fields across both pages:

- Qualified opportunity fund disposition question.
- Part I — Short-Term Capital Gains and Losses: transaction proceeds, basis, adjustments and gain/loss totals for the 1099-B/1099-DA and Form 8949 reporting categories; Form 6252/4684/6781/8824 amounts; K-1 amounts; short-term loss carryover and net short-term total.
- Part II — Long-Term Capital Gains and Losses: corresponding transaction categories, other long-term gains, K-1 amounts, capital gain distributions, loss carryover and net long-term total.
- Part III — Summary: combined gain/loss, worksheet indicators and amounts, deductible capital loss limit and qualified-dividend indicator.
- Form 8949 categories are represented as separate proceeds, basis, adjustment and gain/loss fields. Transaction-level evidence remains in Form 8949, not duplicated here.

## Printed arithmetic and Form 1040 lineage

| Schedule D line | Printed operation | Form 1040 destination |
|---|---|---|
| 1a/1b/2/3 and 8a/8b/9/10 gain/loss | Proceeds less basis plus adjustments | — |
| 7 | Combine short-term lines 1a through 6 | — |
| 15 | Combine long-term lines 8a through 14 | — |
| 16 | Combine lines 7 and 15 | Line 7a when gain |
| 21 | Apply $3,000 ($1,500 MFS) net capital loss limit to a loss on line 16 | Line 7a when loss |

Form 1040 line 3a feeds the Schedule D qualified-dividend question on line 22. The Form 1040 output edges are conditional and remain unreviewed.

## Trust and limitations

All fields and relationships remain extracted/unreviewed. The catalog does not parse Form 8949 transactions, determine holding periods or basis, calculate wash-sale adjustments, apply carryover worksheets, determine special 28%/unrecaptured section 1250 gains, or compute qualified-dividend/capital-gain tax. Those require additional source models, evidence, reviewed tax rules and deterministic tests.
