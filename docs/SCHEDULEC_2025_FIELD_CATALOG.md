# Schedule C (Form 1040), 2025 — Extracted Field Catalog

**Official source:** [IRS Schedule C (2025)](https://www.irs.gov/pub/irs-prior/f1040sc--2025.pdf)  
**Source ID:** `irs:schedule-c:2025:v1`  
**API:** `GET /v1/forms/schedule-c/2025/fields`  
**Status:** Extracted candidate; not human-reviewed.

## Coverage

The catalog contains 71 typed fields across the two-page schedule:

- Business identity and reporting metadata: activity, business code, business name, EIN, address, accounting method, material participation, new business and Forms 1099 indicators.
- Part I — Income: gross receipts, returns/allowances, cost of goods sold, gross profit, other income and gross income.
- Part II — Expenses: expense categories, total expenses, tentative profit/loss, home-office expenses and at-risk indicators.
- Part III — Cost of Goods Sold: inventory valuation method, opening/closing inventory, purchases, labor, materials, other costs and COGS.
- Part IV — Vehicle information: placed-in-service date, business/commuting/other miles and substantiation/personal-use questions.
- Part V — Other expenses total.
- Square footage, mileage, dates, checkboxes, business identifiers and monetary amounts use distinct field types.

## Printed arithmetic and cross-form lineage

| Schedule C line | Printed operation | Destination |
|---|---|---|
| 3 | Line 1 less line 2 | — |
| 4 | Cost of goods sold from line 42 | — |
| 5 | Line 3 less line 4 | — |
| 7 | Lines 5 and 6 | — |
| 28 | Sum of expense lines 8 through 27b | — |
| 29 | Line 7 less line 28 | — |
| 31 | Line 29 less line 30 | Schedule 1 line 3 when applicable |
| 40 | Sum of inventory/cost lines 35 through 39 | — |
| 42 | Line 40 less line 41 | Schedule C line 4 |

The graph connects Schedule C line 31 to Schedule 1 line 3 as an extracted candidate mapping. The printed instructions condition the treatment of losses on investment-at-risk and other limitations; those rules are not executed here.

## Trust and limitations

All fields and edges remain extracted/unreviewed. The catalog does not calculate depreciation, home-office deductions, vehicle expenses, inventory valuation, business loss limitations or self-employment tax. Detailed instructions and supporting forms (including Form 4562, Form 8829, Form 6198 and Schedule SE) need their own source-backed models and reviewed deterministic rules.
