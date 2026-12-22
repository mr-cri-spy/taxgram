# Acceptance status

## Verified locally

- 25 V2 tests passed.
- 63 existing non-browser tests passed.
- 13 existing runner tests passed with the private case archive.
- The source-only Form 1040 capital gain candidate matched the reference.
- Source-only Schedule SE lines 12 and 13 and Form 8959 line 18 matched the
  reference after candidate execution, under the distinct-record and payroll
  scope assertions.
- The persisted RDF graph matches the graph builder and ordered operands
  survive serialization.
- Input overrides and unsupported years are rejected.
- A separate frozen-draft comparator checks 2025 form fields and source hashes.
- Synthetic draft, rental limitation, QBI threshold, deduction limit, graph
  view and report escaping checks passed.

The browser smoke test passed in the previous GitHub Actions run. The latest
commit must pass its own workflow. Local Chromium was unavailable. Graph view
data and JavaScript syntax were checked.

## Outstanding acceptance

The complete MFJ1 return has not been independently generated or validated.
The available source set does not establish all basis, at-risk, passive,
deduction, credit and classification decisions. The extended draft requires
documented review of those decisions and only supports the restricted paths
described in the README.

A qualified tax professional must resolve the evidence and scope questions,
then run a separate full-return comparison and investigate differences.
Complete official form rendering, automatic coverage of remaining credits and
adjustments, authenticated tenant isolation, transactional graph storage,
comparative server benchmarks and production security review remain open.
No staging or production deployment has been made.

The frozen-draft comparator was exercised with synthetic candidates against the
private reference reader. This checks parsing and pairing only. It is not an
independent full-return match. The preflight reports outstanding review
assertions without reading reference returns.

## Source-only reconciliation

The private source-only review computed capital gains, partnership income
before rental limitations, Schedule SE and Additional Medicare Tax candidates.
It also calculated conditional income bounds. The bounds are not a finding
that any rental loss is deductible. HSA, charity overlap, medical
reimbursements, itemization, credits, QBI and payment decisions remain open.
