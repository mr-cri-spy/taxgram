# Schedule F (Form 1040), 2025 — Extracted Field Catalog

**Official source:** [IRS Schedule F (2025)](https://www.irs.gov/pub/irs-prior/f1040sf--2025.pdf)  
**Source ID:** `irs:schedule-f:2025:v1`  
**API:** `GET /v1/forms/schedule-f/2025/fields`  
**Status:** Extracted candidate; not human-reviewed.

## Coverage

The catalog contains 84 typed fields across both pages:

- Business identity and reporting metadata: principal crop/activity, agricultural activity code, accounting method, EIN, material participation and Forms 1099 indicators.
- Part I — Farm Income, Cash Method: resale livestock basis, sales of raised products, cooperative distributions, agricultural program payments, CCC loans, crop insurance/disaster proceeds, deferral elections, custom hire and other income.
- Part II — Farm Expenses: 24 expense categories plus six separate description/amount pairs for other expenses, total expenses, net farm profit/loss, reserved line and at-risk indicators.
- Part III — Farm Income, Accrual Method: sales, taxable cooperative/agricultural/CCC amounts, crop insurance, custom hire, other income, inventory, cost of products sold and gross income.
- Cash/accrual method values, booleans, free-text descriptions and money amounts are modeled separately.

## Printed arithmetic and cross-form lineage

| Schedule F line | Printed operation | Destination |
|---|---|---|
| 1c | Line 1a less line 1b | — |
| 9 | Add cash-method taxable income lines | — |
| 33 | Add expense lines 10 through 32f | — |
| 34 | Subtract line 33 from line 9 | Schedule 1 line 6; Schedule SE line 1a when applicable |
| 44 | Add accrual-method taxable income lines | — |
| 47 | Add beginning inventory and purchases | — |
| 49 | Subtract ending inventory from line 47 | — |
| 50 | Subtract line 49 from line 44 | Part I line 9 |

Schedule F line 9 feeds Schedule SE line 15 as gross farm income for the optional-method input. These are candidate lineage edges only.

## Trust and limitations

All fields and edges remain extracted/unreviewed. This catalog does not calculate farm inventory valuation, crop insurance deferrals, conservation expenses, depreciation, section 179, at-risk/passive loss limits or optional-method eligibility. Schedule K-1 and Form 6198 interactions require separate source-backed modeling and reviewed rules.
