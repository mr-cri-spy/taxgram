# TaxGram | 2025 MFJ1 review
Use Python 3.11+ locally in a private directory. Install requirements.txt. The original archive and review outputs contain confidential data. Keep them off screen. Run from this folder.

    python -m pip install -r requirements.txt
    python audit.py case.zip private-review.json
    CASE_ZIP=case.zip python -m unittest -q

audit.py is the new entry point. The nested review object contains the legacy, stricter unchecked run. Top-level source_checks allow provisional sums for distinct identifier pairs. Nobody has certified completeness or checked all corrections. Never upload raw output. Target values appear only after freezing candidates. Form layouts are specific to this case. For untrusted or changed templates, recheck every mapping. No filing or release.

## Scope for the reviewer
Confirm both employees and partnerships, amendments, the 1099-B dates, category and adjustments, carryovers and missing income. Confirm the only income components are wages, interest, ordinary dividends, net capital gain and the two partnership activities. Qualified dividends are a subset. Check that Schedule E has no other amounts, no prior suspended losses, and Schedule 1 has no other income. Resolve basis, at-risk rules, participation, passive income and Form 8582. Check gifts, reimbursement, tax period and actual property tax paid. Verify box 14 code A and wage ownership, no other SE activities, no railroad compensation or special SE methods. Check HSA eligibility and all adjustments separately. Verify all credits, dependents, QBI, deductions, NIIT, tax worksheet, payments and voucher. Confirm filing status and tax year. Stop if outside scope.

Copy decisions.example.json to decisions.json and use it only after independent review. Enter the allowed current rental loss as a positive magnitude. Other adjustments excludes half of SE tax. Enter all other listed totals including explicit zeros, integer cents, supporting evidence and reviewer. Compute line 16 independently using the applicable worksheet. Match line 15 and set scope_verified only after checking every assumption. Decisions are self-attested and must be rechecked if any document changes.

    python reviewed.py case.zip decisions.json scenario.json

This optional scenario propagates supplied decisions to line 24. It cannot establish eligibility, authenticate the reviewer or replace independent calculation of tax. The supplied blank template intentionally fails. No scenario was accepted for the actual case.

Generate an allowlisted status summary with python publish_review.py private-review.json status.json. Keep all outputs outside version control. Check any disclosure manually. The hosted demo is managed separately and contains a fixed status snapshot. It never receives the archive.
