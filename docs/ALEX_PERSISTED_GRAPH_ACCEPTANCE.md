# Alex 2025 — Persisted Graph Acceptance Slice

## Scope

This integration test exercises one synthetic Alex scenario through the persisted calculation-rule
registry, graph planner, deterministic runtime and evidence-lineage trace. It is an engineering
acceptance slice, not a completed tax return or tax-professional sign-off.

## Inputs supplied to the test

| Input | Amount | Evidence fixture |
|---|---:|---|
| W-2 wages | $60,000 | W-2 box 1 |
| Taxable bank interest | $500 | 1099-INT box 1 |
| Adjustments to income | $0 | Explicit scenario assumption |
| 2025 Single standard deduction | $15,750 | IRS source fixture |
| QBI deduction | $0 | Explicit scenario assumption |
| Qualified overtime deduction | $2,000 | Employer qualified-premium evidence fixture |
| Schedule 2 line 3 | $0 | Explicit scenario assumption |
| Form 1040 line 19 credits | $0 | Explicit scenario assumption |
| Form 1040 line 20 credits | $0 | Explicit scenario assumption |
| Form 1040 line 23 other taxes | $0 | Explicit scenario assumption |

Every input is represented as a verified, tax-year-matched FactValue with an evidence identifier.
The test fixture does not contain actual taxpayer documents.

## Calculation graph

1. Line 9 = wages + taxable interest = $60,500.
2. Line 11a = line 9 − adjustments = $60,500.
3. Line 14 = standard deduction + QBI deduction + Schedule 1-A deduction = $17,750.
4. Line 15 = max(0, line 11a − line 14) = $42,750.
5. Line 16 uses the source-backed 2025 Single tax-table row $42,750–$42,800 = $4,895.
6. Line 18 = line 16 + line 17 = $4,895.
7. Line 21 = line 19 + line 20 = $0.
8. Line 22 = max(0, line 18 − line 21) = $4,895.
9. Line 24 = line 22 + line 23 = $4,895.

Each calculation rule is registered as an immutable version, explicitly approved against a reviewed
2025 IRS source fixture, loaded from the SQLAlchemy registry and checked against the exact reviewed
graph dependencies before execution. The result trace includes each rule version, source ID,
authority URI, input evidence and tax-table row identity.

## Conditions and exclusions

The $2,000 must be the eligible FLSA-required overtime premium, not total overtime pay. A real
return must verify the taxpayer's eligibility and source evidence. The explicit zero assumptions
for adjustments, QBI, credits and other taxes must be supported by a completed fact and form-
determination workflow; they cannot be inferred from missing data.

No withholding or payment facts were supplied. Therefore the test does not calculate total
payments, refund or amount owed, and it does not render or file a Form 1040. The result is
conditional and must not be represented as filing-ready.

## 2026

The 2026 IRS Form 1040 instructions remain marked draft as of December 20, 2026. No 2026 rules
are activated by this test; see ALEX_2025_2026_ACCEPTANCE.md for the draft-only guardrail.
