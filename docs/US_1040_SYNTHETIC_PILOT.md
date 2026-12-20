# TaxGram 1040 Review | synthetic design-partner pilot

A read-only second review of five selected concepts on U.S. federal Form 1040:
wages, taxable interest, standard deduction, qualified overtime, and total tax.
The preparer's reported number is compared to the case evidence using the
year-specific graph from PR #54. Findings are not CPA approval.

## Run

After installing the repository in a Python 3.11+ environment:

```sh
python -m taxgram.review_pilot > TaxGram-1040-Pilot.html
python -m taxgram.review_pilot --format json > TaxGram-1040-Pilot.json
python -m taxgram.review_pilot --format worksheet > TaxGram-1040-Baseline.csv
python -m pytest -q tests/test_review_pilot.py
```

Open the HTML locally, expand a line, and work backwards from the prepared
output to the IRS rule and the fixture evidence. Difference is prepared
minus recomputed. Blocked rows have no recomputed amount or difference.
Only supported synthetic scenarios can run; there is no form upload, PII,
network dependency during calculation, e-file, or modification of a return.

## Review session

1. Start with the two Alex controls. Show the year-specific overtime line and
   its schedule, then show an exact IRS tax table row and the upstream inputs.
2. Hand the reviewer the baseline CSV with prepared figures and evidence,
   without the report or fixture key. Ask them to record their findings and elapsed review time.
3. For a less biased comparison, have a second comparable reviewer use the
   report first, or alternate matched case sets across reviewers. Do not treat a
   second pass over already-recalled answers as an independent timing result.
4. Record elapsed time, material discrepancies found/missed, false flags,
   whether the blocked cases are understood, and any time needed to resolve
   or dismiss findings. Report the small sample honestly. No savings claim
   until an actual session runs.
5. Ask the firm whether the report could fit its existing workpaper process
   and what controls would be required before any real-data pilot.

### Fixture key (facilitator only; do not show before timing)

Two clean Alex controls, five one-line prepared-value defects, two cases of
missing/conflicting evidence, and one clean corrected-interest control.
Expected: 39 matching lines, 5 mismatches, 6 blocked lines across 50 checks.
In the evidence cases, interest, qualified overtime (via MAGI), and total tax
block; wages and the standard deduction still resolve.

The full pilot is an internal prototype, not a pilot conducted with a partner.
No authorization to contact firms or to accept taxpayer data is implied.
