# Schedule E (Form 1040), 2025 — Extracted Field Catalog

**Official source:** [IRS Schedule E (2025)](https://www.irs.gov/pub/irs-prior/f1040se--2025.pdf)  
**Source ID:** `irs:schedule-e:2025:v1`  
**API:** `GET /v1/forms/schedule-e/2025/fields`  
**Status:** Extracted candidate; not human-reviewed.

## Coverage

The catalog contains 147 typed fields across both pages:

- Part I — Rental Real Estate and Royalties: 1099 questions; three property records with address, property type, fair-rental/personal-use days and QJV indicator; rents, royalties, 15 expense categories, per-property expense/profit/loss totals, loss-limit inputs and consolidated totals.
- Part II — Partnerships and S Corporations: prior-year loss question; four K-1 entity records with partnership/S-corporation type, foreign entity, EIN, basis and at-risk indicators; passive/nonpassive income/loss and section 179 totals.
- Part III — Estates and Trusts: two K-1 entity records and passive/nonpassive income/loss totals.
- Part IV — REMIC residual holder: entity identity and Schedule Q income components.
- Part V — Summary: farm rental income, total supplemental income/loss and reconciliation fields.

## Printed arithmetic and cross-form lineage

| Schedule E line | Printed operation | Destination |
|---|---|---|
| 20 per property | Sum expense lines 5 through 19 | — |
| 21 per property | Rents/royalties less expenses | — |
| 22 per property | Deductible rental real estate loss after limitation | — |
| 24 | Sum positive line 21 amounts | — |
| 25 | Sum royalty losses and deductible rental losses | — |
| 26 | Combine lines 24 and 25 | — |
| 30–32 | Partnership/S corporation income and loss totals | — |
| 35–37 | Estate/trust income and loss totals | — |
| 39 | REMIC income total | — |
| 41 | Combine lines 26, 32, 37, 39 and 40 | Schedule 1 line 5 |

Schedule E line 41 is connected to Schedule 1 line 5 as an extracted candidate output. Passive activity, at-risk, basis and other loss limitations remain unresolved until their supporting forms and reviewed rules are modeled.

## Trust and limitations

All fields and edges remain extracted/unreviewed. This catalog does not determine passive/nonpassive status, partnership basis, at-risk limitations, passive loss allowance, depreciation, rental real-estate professional status or farm-rental treatment. Form 8582, Form 6198, Form 4835 and source Schedule K-1 data require separate source-backed models and deterministic review.
