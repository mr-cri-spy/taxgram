# TaxGram Implementation Roadmap

## M0 — Repository foundation (completed for initial slice)
- [x] Independent TaxGram package and API namespace.
- [x] Typed source, fact, graph node and edge models.
- [x] Tax-year-filtered upstream traversal.
- [x] Provenance validation for rule/form/calculation nodes and graph edges.
- [x] Decimal deterministic calculation execution with verified-input gate.
- [x] Append-only source review lifecycle.
- [x] Core and API tests plus CI workflow.

## M1 — IRS source intelligence (in progress)
- [x] Candidate Form 1040 2025 and instructions metadata from the uploaded source register.
- [x] Bounded official HTTPS PDF retrieval with redirect allowlist.
- [x] Content-addressed local PDF artifact store with integrity checks.
- [x] SQLAlchemy source repository and first Alembic migration.
- [ ] Retrieve and independently verify candidate documents in a controlled environment.
- [ ] Persist production source metadata in managed PostgreSQL.
- [ ] Add encrypted object storage, extraction workers and source coverage reports.

## M2 — Ontology and graph
- [ ] Tax ontology import and versioned concepts.
- [ ] Relationship provenance and temporal assertions.
- [ ] Duplicate/entity resolution and graph validation.
- [ ] Query and traversal API with lineage explanations.
- [ ] Visual graph explorer backed by persisted graph data.

## M3 — Form intelligence
- [ ] Form 1040 2025 field inventory from official PDF/instructions.
- [ ] Schedule relationships and field dependencies.
- [ ] Evidence requirements and field validation.

## M4 — Execution
- [ ] Evidence-to-fact mapping and conflict review.
- [ ] Approved rule registry and tax-year selection.
- [ ] Calculation catalogue migration and regression tests.
- [ ] Graph-driven dependency execution, blocked reasons and output lineage.

## M5 — Product and governance
- [x] Initial React/TypeScript TaxGram workspace shell.
- [x] API-backed overview and source library.
- [ ] Full source library, ontology studio, graph explorer, evidence review and calculation workbench.
- [ ] Authentication, RBAC, tenant isolation, audit and secure storage.

## M6 — Demonstration and deployment
- [ ] Synthetic scenarios and end-to-end acceptance.
- [ ] Security/privacy tests, CI and deployment runbook.
- [ ] Tax-professional review before any filing-oriented claims.
