# Alex Acceptance Test — IRS Source Review Notes

**Review date:** 2026-12-20  
**Scope:** Official IRS source review for the synthetic Alex exercise  
**Status:** Initial source review; not a tax-professional sign-off  
**Important:** 2026 tax-year IRS forms and instructions located during this review are explicitly marked draft. Draft material is not a filing authority and must not be treated as final.

## 1. 2025 source findings

| Requirement | IRS source finding | TaxGram implication |
|---|---|---|
| Wages | 2025 Form 1040 instructions identify W-2 box 1 wages for line 1a; line 1z aggregates lines 1a–1h. | Preserve W-2 box 1 as the source fact; do not subtract overtime from wages. |
| Taxable bank interest | 2025 instructions say total taxable interest is reported on Form 1040 line 2b. Schedule B is required when taxable interest exceeds $1,500 or another Schedule B condition applies. | $500 interest maps to line 2b; this amount alone does not exceed the $1,500 threshold. Still evaluate other Schedule B triggers if the scenario changes. |
| AGI | Form 1040 computes total income and adjustments to reach AGI. With no other income or adjustments, the synthetic facts produce $60,500 total income/AGI. | Use explicit arithmetic dependencies and verified facts; do not infer absent values. |
| Standard deduction | 2025 standard deduction for Single is $15,750. | The test uses the standard deduction, subject to checking dependent, dual-status, age and blindness exceptions. Alex is stated age 35 and not claimable by another taxpayer. |
| Overtime deduction | 2025 Schedule 1-A Part III applies to qualified FLSA overtime; maximum $12,500 for Single; phaseout begins above $150,000 MAGI. Qualified overtime means the FLSA-required premium portion above regular pay, generally the “half” portion of time-and-a-half. | The $2,000 is deductible only if it represents the supported qualified premium amount and Alex meets eligibility. It remains in gross wages and is separately deducted. |
| Schedule 1-A destination | 2025 Schedule 1-A line 38 transfers to Form 1040 line 13b. | Store this as a 2025-only form mapping. |
| Tax table | For taxable income below $100,000, 2025 instructions require the Tax Table (unless a special method applies). | Use the official table row, not only a bracket formula. |

### 2025 conditional calculation path

If the stated $2,000 is substantiated as qualified overtime compensation, Alex has a valid employment SSN, no phaseout applies, and the other supplied facts are complete:

- Form 1040 line 1a / 1z: $60,000 wages.
- Form 1040 line 2b: $500 taxable interest.
- Total income / AGI: $60,500.
- Form 1040 line 12e: $15,750 standard deduction.
- Schedule 1-A additional deduction: $2,000, transferred to Form 1040 line 13b.
- Taxable income: $42,750.
- 2025 Tax Table row $42,750–$42,800, Single column: **$4,895** on Form 1040 line 16.

This is a conditional calculation derived from the scenario and the cited IRS instructions. It is not yet a completed TaxGram engine acceptance result. Other taxes/credits and total tax lines must still be traced through the complete form instructions. No refund or balance due can be calculated because withholding and payments were not supplied.

## 2. Overtime rules: 2025 versus 2026

### 2025

The 2025 Form 1040 instructions explain that overtime compensation remains included in gross income. The deduction applies only to qualified overtime required under FLSA section 7 and above the regular rate. For ordinary time-and-a-half, the qualified premium is the “half” component, not all overtime wages.

The 2025 instructions state that W-2 forms were not required to separately account for qualified overtime. They allow employer statements and specified methods to determine the premium portion where a separate W-2 amount is unavailable. TaxGram must store the source statement and calculation method as evidence.

### 2026

IRS Fact Sheet FS-2026-13 says employers must report qualified overtime compensation paid beginning in 2026 on Form W-2 box 12, code TT. It further states that for tax years after 2025, an employee may not include an amount in the deduction if it is not reported in box 12, code TT; an employee who believes the amount is understated must request a corrected Form W-2.

Therefore, the Alex test's 2026 $2,000 deduction cannot be approved from the scenario wording alone. The test needs a synthetic W-2 box 12 code TT fact for $2,000 and the appropriate SSN eligibility fact. If the box 12 code TT evidence is absent, TaxGram must block the deduction while still including the overtime wages in gross wages.

## 3. 2026 form and instruction availability

The IRS draft-tax-forms page lists 2026 Form 1040 and 2026 Instructions for Form 1040 as draft material and explicitly warns users not to file draft forms or rely on draft instructions/publications.

The draft 2026 Form 1040 currently shows:
- Single standard deduction: $16,100.
- Schedule 1-A additional deductions transferred from line 44 to Form 1040 line 13a.
- A revised form layout and identity questions.

These values and line mappings are useful for provisional schema research only. TaxGram must tag the 2026 form, instructions, Schedule 1-A and tax tables as DRAFT and prohibit them from satisfying final-authority gates. The standard deduction amount is also listed in IRS Internal Revenue Manual guidance, but that does not make draft Form 1040 line mapping or draft tax-table materials final.

## 4. Source register to ingest and review

| Source | URL | Use | Authority/review state |
|---|---|---|---|
| 2025 Instructions for Form 1040 | https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf | Line mappings, standard deduction, taxable interest, overtime deduction and tax table | Official 2025 instructions; source version and extraction still need repository ingestion/review |
| 2025 Form 1040 PDF | https://www.irs.gov/pub/irs-prior/f1040--2025.pdf | Output form fields and printed line layout | Official historical form; ingest/hash/review required |
| IRS FS-2026-13 | https://www.irs.gov/pub/taxpros/fs-2026-13.pdf | Updated overtime FAQ; 2026 W-2 box 12 code TT requirement | IRS fact sheet; informational guidance, statutory law controls |
| IRS draft-tax-forms page | https://www.irs.gov/draft-tax-forms | Detect draft 2026 forms/instructions and prohibit final use | Official status/disclaimer source |
| 2026 draft Form 1040 | https://www.irs.gov/pub/irs-dft/f1040--dft.pdf | Provisional field/line research only | DRAFT — never final execution authority |
| 2026 draft Instructions for Form 1040 | https://www.irs.gov/pub/irs-dft/i1040gi--dft.pdf | Provisional instructions only | DRAFT — never final execution authority |
| 2026 draft Publication 1040 | https://www.irs.gov/pub/irs-dft/p1040--dft.pdf | Provisional tax table only | DRAFT — never final execution authority |
| IRS IRM standard deduction table | https://www.irs.gov/irm/part3/irm_03-011-006r | Corroborates annual standard deduction amounts | Administrative guidance; not a substitute for final taxpayer instructions |

## 5. Gaps before final acceptance

1. Retrieve and hash all relevant 2025 PDFs and current official HTML/PDF authorities into TaxGram's source store.
2. Extract and review the exact Form 1040 and Schedule 1-A fields and dependencies.
3. Add the missing W-2 withholding fact only if supplied; otherwise keep it missing.
4. Add the 2026 W-2 box 12 code TT evidence to the synthetic fixture or explicitly block the overtime deduction.
5. Verify 2025 tax table selection and Form 1040 line 16 through a reproducible golden test.
6. Verify total tax lines and all applicable zero/non-applicable branches against the full 2025 instructions.
7. Revisit 2026 when final forms, instructions and tax tables are published.
8. Obtain independent tax-professional review before calling any result filing-ready.

## 6. Official references

- [2025 Instructions for Form 1040](https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf)
- [2025 Form 1040 PDF](https://www.irs.gov/pub/irs-prior/f1040--2025.pdf)
- [IRS Fact Sheet FS-2026-13: Qualified overtime compensation](https://www.irs.gov/pub/taxpros/fs-2026-13.pdf)
- [IRS draft tax forms and explicit draft-use warning](https://www.irs.gov/draft-tax-forms)
- [2026 draft Form 1040](https://www.irs.gov/pub/irs-dft/f1040--dft.pdf)
- [2026 draft Instructions for Form 1040](https://www.irs.gov/pub/irs-dft/i1040gi--dft.pdf)
- [2026 draft Publication 1040 tax tables](https://www.irs.gov/pub/irs-dft/p1040--dft.pdf)
- [IRS Internal Revenue Manual: 2026 standard deduction](https://www.irs.gov/irm/part3/irm_03-011-006r)
