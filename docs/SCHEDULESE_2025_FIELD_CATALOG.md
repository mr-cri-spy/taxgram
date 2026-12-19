# Schedule SE (Form 1040), 2025 — Extracted Field Catalog

**Official source:** [IRS Schedule SE (2025)](https://www.irs.gov/pub/irs-prior/f1040sse--2025.pdf)  
**Source ID:** `irs:schedule-se:2025:v1`  
**API:** `GET /v1/forms/schedule-se/2025/fields`  
**Status:** Extracted candidate; not human-reviewed.

## Coverage

The catalog contains 25 typed fields across both pages:

- Part I — Self-Employment Tax: Form 4361 indicator, farm and nonfarm net income, net earnings adjustment, optional-method amount, church employee income, Social Security wage-base inputs, unreported tips, Form 8919 wages, Social Security/Medicare tax and the one-half tax deduction.
- Part II — Optional Methods: farm and nonfarm optional-method limits and amounts.
- Fixed 2025 values such as the $176,100 Social Security wage base and $7,240 optional-method maximum are retained as source-backed reference metadata, not inferred from taxpayer facts.

## Printed arithmetic and cross-form lineage

| Schedule SE line | Printed operation | Destination |
|---|---|---|
| 3 | Add lines 1a, 1b and 2 | — |
| 4a | Apply 92.35% to positive line 3; otherwise use line 3 | — |
| 4c | Add lines 4a and 4b; $400 threshold applies | — |
| 5b | Apply 92.35% to church employee income; under-$100 rule | — |
| 6 | Add lines 4c and 5b | — |
| 8d | Add Social Security wages/tips and Form 8919 wages | — |
| 9 | Subtract line 8d from the Social Security wage base, floor at zero | — |
| 10 / 11 | Apply 12.4% Social Security and 2.9% Medicare rates | — |
| 12 | Add lines 10 and 11 | Schedule 2 line 4 |
| 13 | Multiply line 12 by 50% | Schedule 1 line 15 |

Schedule C line 31 and line 7 feed Schedule SE lines 2 and 17 as candidate input edges. Farm income from Schedule F and K-1s remains external.

## Trust and limitations

All fields and edges remain extracted/unreviewed. The catalog does not determine whether optional methods are available, apply Form 4361 exceptions, handle all church employee rules, aggregate all Social Security wages across employers, calculate Additional Medicare Tax or resolve Schedule K-1 edge cases. Only reviewed rules and deterministic calculation code may drive tax outputs.
