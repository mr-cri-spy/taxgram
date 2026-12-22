# Acceptance status

The existing non-browser suite passed 63 tests. The V2 suite passed 12 tests.
The browser suite could not run because Playwright Chromium installation failed
in this environment.

A source-only MFJ1 adapter produced a candidate capital gain that matched the
reference when compared afterward. The source-only total-income path stopped
at unresolved rental eligibility. A restricted reviewer-assisted draft now
supports a candidate 1040 calculation and an IRS tax worksheet. Its synthetic
test passes. An independently generated and validated full MFJ1 return has not
been established.

The graph is a candidate research model. SHACL checks structural constraints
only. No production deployment was performed.

## Remaining acceptance work

1. Resolve source discrepancies and verify ownership, corrections, basis,
   at-risk and passive activity eligibility.
2. Independently implement and verify remaining deductions, credits, additional
   taxes, withholding, complete forms and automatic form routing.
3. Add approved rule states, complete source mapping and reviewed test vectors.
4. Implement authenticated tenant-scoped graph storage, authorization and query
   resource limits.
5. Benchmark alternative persistent servers and concurrent workloads.
6. Run browser tests and independent full-return comparison before deploying
   staging with real data.
