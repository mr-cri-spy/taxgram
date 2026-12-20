# TaxGram End-to-End Delivery Plan

**Status:** Engineering control document  
**Scope:** U.S. federal individual income tax; IRS-source-backed knowledge and execution  
**Primary acceptance path:** Alex single-taxpayer exercise, tax years 2025 and 2026  
**Next validation path:** MFJ1 From-Account to To-Account reconciliation

## 1. Product outcome

TaxGram must turn taxpayer-provided evidence into a defensible, year-specific federal return workflow:

1. Ingest and version official IRS authorities, forms, instructions, publications and relevant statutory references.
2. Model stable tax concepts separately from year-specific forms, fields, rules, thresholds and line mappings.
3. Ingest taxpayer documents into a tenant/taxpayer-scoped evidence workspace.
4. Extract candidate facts with exact document/page/field provenance and preserve conflicts.
5. Determine which forms and schedules are required from reviewed tax rules and approved facts.
6. Traverse only reviewed, tax-year-applicable graph dependencies.
7. Execute approved calculations in deterministic code using exact decimal arithmetic.
8. Populate output forms from calculation results and verified facts.
9. Explain every material output with source evidence, rule authority, tax year, calculation inputs, formula and software/rule version.
10. Block unsupported, ambiguous, incomplete or unreviewed cases and route them to human review.

The LLM may assist with document classification, candidate extraction, explanation and workflow orchestration. It must not approve tax authority, silently resolve evidence conflicts, invent facts, or perform authoritative arithmetic.

## 2. Non-negotiable engineering principles

- **Output-first:** Start from the target return/form line and trace backward to required facts, rules, schedules and authorities.
- **Model-first:** Keep the canonical ontology independent of any one form layout.
- **Year-aware:** Every tax rule, form, field mapping, threshold and calculation has explicit effective tax-year applicability.
- **Evidence-first:** Every taxpayer fact retains source, page, locator, verbatim quote, normalized value, extractor and review status.
- **Conflict-preserving:** Never overwrite conflicting candidate facts. No missing value is interpreted as zero.
- **Deterministic execution:** Use reviewed specifications and Decimal arithmetic. No LLM arithmetic.
- **Fail-closed:** Unreviewed sources, graph edges, rules, facts, unsupported paths, cycles or missing inputs block execution.
- **Explainability:** Every output amount must have a reproducible dependency and calculation trace.
- **Human authority:** Material ambiguity and legally significant exceptions require review.
- **Honest scope:** Distinguish discovered, retrieved, extracted, reviewed, approved, executable and production-secure states.

## 3. Delivery phases and exit gates

### Phase A — Baseline and architecture integrity
- Audit main, migrations, API, UI, test suite, CI and current open PRs.
- Record the exact commit SHA and test results.
- Resolve stale/conflicting branches without merging unreviewed changes.
- Keep the independent TaxGram repository separate from DragData.

**Exit:** Reproducible baseline; no untracked assumptions about existing functionality.

### Phase B — Canonical tax model and authority
- Define stable ontology concepts and typed relationships.
- Define tax-year versions and valid-time/system-time semantics.
- Model IRS sources, source revisions, form versions, instructions, rules, citations and authority/reliance status.
- Add validation constraints for graph nodes and edges.
- Establish a human-review and approval lifecycle.

**Exit:** A reviewed, versioned model for the narrow Alex test scope, not a claim of complete IRS-wide coverage.

### Phase C — Taxpayer evidence and approved facts
- Support taxpayer-scoped document registration and page-level provenance.
- Extract W-2 and 1099-INT candidates for Alex.
- Preserve original strings, normalized Decimals and exact source locators.
- Detect duplicate/conflicting facts.
- Require reviewer approval before facts become executable inputs.

**Exit:** Alex's wages, qualified overtime amount and interest are traceable and approved, or the run is blocked with a precise reason.

### Phase D — Form determination and graph execution
- Determine required output forms from reviewed rules and taxpayer facts.
- Build an execution plan from approved graph dependencies.
- Validate tax-year compatibility, source/rule approval, fact approval, required inputs, aggregation rules and acyclic dependencies.
- Execute the plan in deterministic topological order.

**Exit:** The system can show why each form/schedule is required and can execute only the approved calculation path.

### Phase E — Alex acceptance test
- Produce 2025 and 2026 federal return calculations from the same taxpayer facts.
- Show the exact form/line mapping for each year.
- Show all rule and IRS authority citations, input facts and intermediate arithmetic.
- Compare the year-specific differences.
- Independently reconcile against official IRS forms, instructions, worksheets and tax tables where published.

**Exit:** Every expected output has a reproducible trace; all mismatches are resolved or explicitly blocked. Do not claim a filing-ready return without independent tax-professional review.

### Phase F — MFJ1 end-to-end exercise
- Inventory and classify every From-Account document.
- Extract and approve facts with page/field provenance.
- Determine required forms and schedules from reviewed rules.
- Reconcile generated To-Account forms against the preparer's output.
- Explain every difference; do not force a match when evidence is incomplete or the preparer's output contains unsupported assumptions.

**Exit:** Document-level coverage, form-selection rationale, line-by-line reconciliation and exception report.

### Phase G — Productization and production readiness
- Complete authenticated upload and taxpayer workspace.
- Enforce tenant isolation, RBAC, encryption/key management, malware scanning, retention and audit controls.
- Add monitoring, backups, restore tests, deployment, incident procedures and security review.
- Verify desktop/mobile UX and accessibility.
- Obtain tax-domain professional review before representing outputs as filing-ready.

**Exit:** Security and operational controls independently verified; no production claims based solely on CI.

## 4. Immediate engineering priorities

1. Establish a trustworthy main-branch baseline and resolve the stale Schedule 2 PR without blindly merging it.
2. Build a small, versioned rule/calculation specification for Alex; do not expand more schedule catalogs until the execution path works.
3. Add executable graph traversal with approved rule and fact inputs, not merely a readiness planner.
4. Add a trace object for every computed line: output, formula, operands, tax year, rule ID/version, IRS authority, evidence IDs and rounding policy.
5. Add golden tests against official IRS examples/tables and a second independent review.
6. Generate the return representation only after calculations pass all gates.

## 5. Definition of done

TaxGram is not end-to-end complete merely because forms are catalogued, graph nodes exist, APIs return data, or CI passes.

For the Alex path, done means:
- taxpayer inputs are evidenced and approved;
- required forms are derived by reviewed rules;
- graph traversal returns a complete, acyclic, tax-year-correct execution plan;
- deterministic calculations run from approved inputs;
- every output line has complete lineage and authority;
- missing withholding is reported as missing, not zero;
- refund/balance due is not calculated without the required payment/withholding inputs;
- output values reconcile to authoritative IRS instructions/tables;
- 2025 and 2026 differences are explained and independently checked.

For MFJ1, done additionally means all source and output documents have been inventoried and reconciled, and unresolved differences remain visible.

## 6. Current implementation boundary

The repository already has source-catalog, form-field, candidate graph, taxpayer evidence, review and fail-closed readiness foundations. These are useful building blocks, not proof of a completed tax return engine. Existing source candidates, ontology concepts and graph edges must remain explicitly unapproved until reviewed. Current evidence persistence is not an authentication boundary. Production security and deployment remain separate gates.
