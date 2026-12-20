# Alex Acceptance Test — 2025 and 2026

**Purpose:** Prove one simple federal individual return end-to-end before adding more platform breadth.  
**Owner:** TaxGram engineering  
**Acceptance status:** Not yet executed or tax-professionally signed off  
**Taxpayer data:** Synthetic test case only

## 1. Scenario supplied by Nagesh

- Taxpayer: Alex, age 35.
- Filing status: Single.
- Valid Social Security number.
- No dependents.
- Cannot be claimed as a dependent by another taxpayer.
- Uses the standard deduction.
- No other income, deductions or credits.
- Wages: **$60,000**, including **$2,000 of qualified overtime compensation**.
- Bank interest: **$500**.
- Required output: federal Form 1040 for tax years **2025 and 2026**, from wages through total tax.
- Required explanation: for every populated line, expose the governing rule, IRS authority, tax year, source inputs and calculation trace.
- Required comparison: explain what changed between years, what was confusing and how correctness was established.

## 2. Input interpretation and unresolved details

The stated $2,000 is treated as the supplied qualified-overtime-compensation amount for test setup, but the implementation must preserve this as an explicitly stated input and must not infer it from total wages. Before allowing a deduction, verify the statutory definition, eligible premium component, employer reporting/evidence requirements and year-specific limits against authoritative sources. If the supplied amount is not sufficient to establish the eligible deduction, block or mark it for review rather than silently assuming eligibility.

No federal income tax withholding, estimated payments, refundable credits or other payment facts were supplied. Therefore:
- Do not invent Form W-2 Box 2 withholding.
- Do not interpret missing withholding as zero.
- Do not claim a refund or amount owed.
- A total-tax calculation may be shown only when all required tax inputs and applicable rules are verified.
- Payment/balance-due lines must remain missing or blocked until required payment facts are supplied.


## 2A. Tax-year-specific overtime evidence requirements

- **2025:** IRS instructions state that qualified overtime was not required to be separately reported on Form W-2 for 2025. A separately stated employer amount may be used; where absent, the instructions describe permitted methods for determining the FLSA premium portion. Preserve the employer statement/payroll evidence and the method used. Do not treat total overtime pay as qualified overtime automatically.
- **2026:** IRS guidance states employers must report qualified overtime on Form W-2, box 12, code TT. For tax years after 2025, amounts not reported in that field may not be included in the deduction; the employee generally must seek a corrected W-2 if understated. The Alex scenario therefore needs an explicit W-2 box 12 code TT evidence item for the $2,000 before the 2026 overtime deduction can be approved.
- In both years, overtime remains included in gross wages; the deduction is separately claimed through Schedule 1-A and is not a wage exclusion.
- The $2,000 must be interpreted as the qualified FLSA overtime premium, not the full overtime wages. Evidence must support FLSA coverage/non-exempt status and the eligible premium amount, or a reviewer must explicitly approve the relevant evidence method.
- The 2025 Form 1040 instructions map Schedule 1-A line 38 to Form 1040 line 13b. The 2026 draft Form 1040 shows Schedule 1-A line 44 transferring to Form 1040 line 13a; this is a provisional layout reference only until the IRS publishes final 2026 instructions and forms.

## 3. Required source set

For each tax year, record exact source identifiers, official IRS URLs, revision/publication dates, retrieval timestamps and SHA-256 hashes where available. At minimum evaluate:
- Form 1040 and its instructions for the relevant tax year.
- Schedule 1 and Schedule 1-A where applicable.
- Schedule B if required for interest reporting under the applicable rules.
- The applicable tax computation worksheet or tax table.
- IRS publications/instructions that govern qualified overtime compensation and taxable bank interest.
- Relevant statutory authority and effective-date provisions for material law changes.

A source is not approved merely because it was downloaded or its fields were extracted. Human review must approve the exact source version and the rules derived from it.

**2026 availability gate:** If final 2026 IRS forms, instructions or tax tables have not been published at execution time, label the 2026 result as provisional and cite the controlling enacted law and available official guidance. Do not present a draft or projected form layout as a final IRS form.

## 4. Required model

Represent these separately:
- Stable concepts: wages, qualified overtime compensation, taxable interest, adjusted gross income, standard deduction, taxable income, income tax, total tax, withholding and payments.
- Tax-year-specific form definitions and line mappings.
- Tax-year-specific rules, eligibility predicates, thresholds, phaseouts, limits and rounding policy.
- Evidence facts and review status.
- Calculation nodes and dependencies.
- Source authority, publication/revision metadata and approval status.

Each rule must carry:
- stable rule ID and immutable version;
- tax-year/effective-date interval;
- eligibility predicate;
- formula or deterministic implementation reference;
- input concept IDs and output concept ID;
- rounding policy;
- authoritative citation(s);
- reviewer and approval timestamp;
- test vectors and expected outcomes.

## 5. Required execution trace

For every computed Form 1040 line, provide:
1. Form identifier and tax year.
2. Printed line number and label for that year's form.
3. Normalized tax concept.
4. Source evidence IDs and exact page/field locators.
5. Governing rule ID/version and IRS authority.
6. Input values and units.
7. Deterministic formula and intermediate values.
8. Rounding behavior.
9. Output value and status: computed, reported, missing, blocked or review-required.
10. Graph path/dependency IDs.

A user must be able to traverse backward from a Form 1040 output line to every source fact and rule used.

## 6. Test matrix

| Test | Expected behavior |
|---|---|
| W-2 wages present and approved | Map wages to the correct year-specific Form 1040 wage line |
| Qualified overtime amount present but eligibility not reviewed | Block deduction and explain missing approval |
| Qualified overtime eligibility approved | Apply only the amount allowed by the applicable year's rule and limits |
| Taxable bank interest present and approved | Map to the correct year-specific interest line |
| No other income | Do not manufacture additional income |
| Standard deduction selected | Apply correct year-specific standard deduction rule and amount |
| No dependents | Dependent/credit calculations remain absent unless a rule independently requires them |
| No withholding supplied | Keep withholding missing; do not calculate refund or amount owed |
| 2025/2026 line numbers differ | Resolve by versioned form mapping, never by hard-coded cross-year line number |
| IRS source version unreviewed | Block final execution |
| Required fact missing | Block dependent calculation; missing is not zero |
| Conflicting W-2/interest facts | Preserve conflict and require review |
| Calculation graph contains a cycle | Reject execution |
| Re-run with same approved inputs/rule versions | Produce identical deterministic results and trace |

## 7. Independent correctness checks

- Compare each form line and instruction to the exact official IRS tax-year version.
- Independently recompute arithmetic using a separate script or hand calculation.
- Verify tax table/worksheet selection and rounding rules, not just the underlying formula.
- Check the overtime deduction's statutory eligibility, premium definition, limits and phaseout.
- Confirm taxable interest treatment and any filing threshold/reporting implications.
- Have a qualified tax professional review material tax interpretations before calling the result filing-ready.
- Record discrepancies and their resolution in the test report.

## 8. Deliverables

- Versioned source register for each year.
- Reviewed ontology/rule subset for this scenario.
- Synthetic input evidence package and approved facts.
- Generated form-selection explanation.
- Execution graph and trace.
- 2025 calculation output.
- 2026 calculation output, clearly marked provisional if final IRS materials are unavailable.
- Year-over-year comparison.
- Independent verification report.
- One-page explanation of changes, uncertainties and correctness evidence.

## 9. Pass criteria

The test passes only when all populated values are supported by approved facts and reviewed year-specific rules; all calculations are deterministic; all outputs have complete provenance; all official-source comparisons reconcile; and missing payment inputs remain explicitly missing. A successful API response, a non-empty graph or a passing unit-test suite alone is not a pass.


## 6. Conditional 2025 total-tax arithmetic fixture

A synthetic runtime integration test now exercises the Form 1040 arithmetic chain from line 16 through line 24:

- Line 18 = line 16 + line 17.
- Line 21 = line 19 + line 20.
- Line 22 = max(0, line 18 − line 21).
- Line 24 = line 22 + line 23.

For the Alex fixture, line 16 is $4,895 and the test supplies explicit, evidence-tagged zero facts for lines 17, 19, 20 and 23. Under those explicit scenario assumptions, line 24 evaluates to $4,895 and carries evidence/rule lineage through the graph.

This is a deterministic arithmetic integration test, not a tax-professional approval or proof that all relevant forms have been ruled out. The scenario's original statement of no other income, deductions or credits does not by itself establish that no other taxes apply. The zero for line 23 must be supported by a completed form-determination/review process in a real return. Likewise, no withholding or payment facts were supplied, so refund and amount-owed outputs remain unavailable.


## 7. Current IRS publication gate for tax year 2026

As checked on December 20, 2026, the IRS's 2026 Instructions for Form 1040 are still marked
**TREASURY/IRS AND OMB USE ONLY DRAFT** and explicitly say not to file draft forms or rely on
draft instructions. The IRS draft list shows the 2026 Form 1040 posted December 1, 2026 and
the 2026 instructions posted November 24, 2026. Therefore TaxGram must not activate 2026
calculation rules or represent a 2026 result as final based on these materials.

The draft materials identify important year-specific changes that the model must be prepared
to version separately when final materials are published:

- 2026 Single standard deduction shown in the draft: $16,100.
- Form 1040 line 13a/13b ordering is flipped compared with 2025: Schedule 1-A deductions move
  to line 13a and the QBI deduction to line 13b.
- Total tax is split into lines 24a and 24b in the draft; line 24b is for the section 1062
  qualified farmland installment.
- A new Schedule 3-A is used for certain refundable credits.
- Qualified overtime reporting in the draft instructions uses W-2 box 12, code TT, with
  corresponding 1099 reporting fields for nonemployee compensation.

These are draft-only observations, not executable TaxGram tax rules. The 2026 Alex acceptance
test remains blocked pending final IRS forms, instructions and tax tables, followed by source
review, rule approval and independent validation. The $2,000 overtime fact must be supported
by the tax-year-appropriate reporting evidence before any deduction is allowed.

Official references:
- 2026 draft Instructions for Form 1040:
  https://www.irs.gov/pub/irs-dft/i1040gi--dft.pdf
- IRS draft tax forms index:
  https://www.irs.gov/draft-tax-forms
