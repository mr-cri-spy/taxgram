# TaxGram Implementation Roadmap

## M0 — Repository foundation
- [x] Independent TaxGram package and API namespace.
- [x] Typed source, fact, graph node and edge models.
- [x] Tax-year-filtered upstream traversal with reviewed-edge gate.
- [x] Decimal deterministic calculation foundation.
- [x] Source governance, PDF retrieval and initial source persistence.

## M1 — IRS source intelligence (in progress)
- [x] Candidate Form 1040 2025 and instructions metadata from the uploaded source register.
- [x] Bounded official HTTPS PDF retrieval and content-addressed local artifact store.
- [x] SQLAlchemy source repository and first Alembic migration.
- [ ] Retrieve, hash and independently review the candidate IRS documents.
- [ ] Managed PostgreSQL and encrypted object storage.
- [ ] Extraction workers and source coverage reports.

## M2 — Ontology and graph (in progress)
- [x] Candidate Form 1040 source node and 87 line-field nodes.
- [x] Starter ontology with 21 source-scoped tax concepts and field mappings.
- [x] Explicit on-form arithmetic relationships with provenance.
- [x] Reviewed-edge gate for default graph traversal.
- [ ] Expand ontology with reviewed statutory definitions, tax rules, eligibility conditions and exceptions.
- [ ] Persisted graph repository and graph assertion approval workflow.
- [ ] Interactive spatial graph explorer and lineage panels.
- [ ] Duplicate/entity resolution and graph validation expansion.

## M3 — Form intelligence
- [x] Extract 87 line-level Form 1040 2025 fields from official PDF.
- [x] Capture explicit on-form arithmetic dependencies and external schedule references.
- [ ] Complete identity, filing status, dependent and signature field models.
- [ ] Human-review and approve field inventory and dependency mappings.
- [ ] Ingest and model referenced schedules and their fields.

## M4 — Execution
- [ ] Evidence-to-fact mapping and conflict review.
- [ ] Approved rule registry and tax-year selection.
- [ ] Calculation catalogue migration and regression tests.
- [ ] Graph-driven dependency execution, blocked reasons and output lineage.

## M5 — Product and governance
- [x] React/TypeScript workspace shell and API-backed source/form/graph pages.
- [ ] Evidence review, ontology studio and calculation workbench.
- [ ] Authentication, RBAC, tenant isolation, audit and secure storage.

## M6 — Demonstration and deployment
- [ ] Synthetic scenarios and end-to-end acceptance.
- [ ] Security/privacy tests, CI and deployment runbook.
- [ ] Tax-professional review before any filing-oriented claims.
