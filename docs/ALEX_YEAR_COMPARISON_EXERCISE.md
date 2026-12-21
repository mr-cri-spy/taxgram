# 1040 year comparison — synthetic acceptance exercise

**Scope:** federal Form 1040 through total tax; single filer, age 35, valid SSN,
not a dependent, no dependents, standard deduction; $60,000 wages including
$2,000 qualified overtime premium, $500 taxable bank interest, no other income,
deductions or credits. Assumptions: ordinary domestic W-2 wages, no other
taxes or MAGI adjustments, not blind. No real taxpayer documents are present.
The code is a bounded teaching/review artifact and does not bypass production
source review or activate a production calculation rule.

## Reproduce

```sh
python scripts/alex_year_comparison.py
python scripts/alex_year_comparison.py --year 2025 --line 1040:13b
python scripts/alex_year_comparison.py --year 2026 --line 1040:24a
python -m unittest discover -s tests -p test_alex_year_comparison.py -v
```

Each JSON field includes tax year, source URL, locator, rule version, operation,
value and upstream dependencies. Use the line argument to traverse only the
selected output's ancestor graph. Node IDs are scoped by the enclosing year;
never merge years based on printed line numbers alone.

| Concept | 2025 line / amount | 2026 line / amount |
|---|---|---|
| Wages | 1a / $60,000 | 1a / $60,000 |
| Taxable interest | 2b / $500 | 2b / $500 |
| Total income | 9 / $60,500 | 9 / $60,500 |
| Adjusted gross income | 11a / $60,500 | 11a / $60,500 |
| Standard deduction | 12e / $15,750 | 12e / $16,100 |
| Qualified overtime deduction | Schedule 1-A 21 / $2,000 | Schedule 1-A 27 / $2,000 |
| Additional deductions | 13b / $2,000 | 13a / $2,000 |
| Total deductions | 14 / $17,750 | 14 / $18,100 |
| Taxable income | 15 / $42,750 | 15 / $42,400 |
| Income tax | 16 / $4,895 | 16 / $4,843 |
| Total tax | 24 / $4,895 | 24a / $4,843 |

```mermaid
flowchart TD
  W["Wages 60,000"] --> I["1040 9: 60,500"]
  B["Interest 500"] --> I
  I --> AGI["1040 11a: 60,500"]
  OT["Qualified premium 2,000 (already in wages)"] --> Q["Schedule 1-A: cap and phaseout"]
  AGI --> Q
  Q --> D["Additional deduction: 2,000"]
  AGI --> TI["1040 15: taxable income"]
  D --> DD["1040 14: deductions"]
  SD["Year-specific standard deduction"] --> DD
  DD --> TI
  TI --> TT["IRS tax table: single column"]
  TT --> T["1040 total tax"]
```

## What changes and how to explain it

The wages include the qualified premium; the premium is not additional income
and must not be subtracted at AGI. The additional deduction is below AGI.
The standard deduction rises by $350, and the income-tax table changes.
The single-filer overtime cap is $12,500, and the MAGI phaseout starts at
$150,000. In this scenario the cap does not bind and no phaseout applies.

The key technical risk is confusing business-income and additional-deduction
line numbers across years. In 2025 Schedule 1-A line 21 flows through line 38
to Form 1040 line 13b; in 2026 it flows from line 27 through line 44 to line 13a.
The 2026 Form 1040 also introduces line 12f (not applicable here), and line 24a
is total tax; line 24c includes any Form 1062 amount, absent here.

The tax is taken from official table intervals, not direct bracket arithmetic
on exact taxable income. For a separate reasonableness check, the midpoints
of these table bands are $42,775 and $42,425. Applying the respective 10% and
12% single-filer bands to the midpoint and rounding to whole dollars reproduces
$4,895 and $4,843. This is not a replacement for the IRS tax table.

## Authorities checked

- 2025 Form 1040: https://www.irs.gov/pub/irs-prior/f1040--2025.pdf
- 2026 Form 1040: https://www.irs.gov/pub/irs-prior/f1040--2026.pdf
- 2025 Schedule 1-A: https://www.irs.gov/pub/irs-prior/f1040s1a--2025.pdf
- 2026 Schedule 1-A: https://www.irs.gov/pub/irs-prior/f1040s1a--2026.pdf
- 2025 instructions, tax-table row $42,750–$42,800, single $4,895:
  https://www.irs.gov/instructions/i1040gi
- 2026 Publication 1040, tax-table row $42,400–$42,450, single $4,843:
  https://www.irs.gov/pub/irs-pdf/p1040.pdf#page=7
- IRS year-specific deductions:
  https://www.irs.gov/newsroom/working-families-tax-cuts-individuals-and-workers
- IRS overtime reporting and limits, IRM 21.6.4.4.3.2:
  https://www.irs.gov/irm/part21/irm_21-006-004r

Sources and relevant fields were checked against publicly indexed IRS
materials. Source PDFs were not downloaded, hashed or added to the production
review registry in this exercise. IRS ATS validation and tax-professional
review are outstanding. Taxpayer identity, withholding, payment, refund,
e-file, PDF completion and other unsupported scenarios are deliberately excluded.
The exercise records nonapplicable monetary concepts as zero only when the
scenario explicitly excludes them; this is not a prescription to print zeros
in every unused field of a filed return.
