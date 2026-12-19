# TaxGram Implementation Roadmap

## M0 — Repository foundation
- [x] Independent TaxGram package and API namespace.
- [x] Typed source, fact, graph node and edge models.
- [x] Tax-year-filtered traversal with reviewed-edge gate.
- [x] Decimal deterministic calculation foundation.
- [x] Source governance, bounded PDF retrieval, content-addressed storage and initial source persistence.

## M1 — IRS source intelligence (in progress)
- [x] Register Form 1040 and instructions as 2025 source candidates.
- [x] Add ten core 2025 supporting schedules to the source registry.
- [x] Bounded official HTTPS PDF retrieval and content-addressed local artifact store.
- [x] SQLAlchemy source repository and first Alembic migration.
- [x] Batch ingestion CLI and retrieval hash/timestamp persistence.
- [ ] Execute retrieval against all 12 candidates and reconcile failures.
- [ ] Independently review source version, completeness and tax-year applicability.
- [ ] Managed PostgreSQL, encrypted object storage and extraction workers.
- [ ] Extract document text with page-level locators and source coverage reports.

## M2 — Ontology and graph (in progress)
- [x] Candidate Form 1040 source node and 87 line/option field nodes.
- [x] Starter ontology with 21 source-scoped concepts and field mappings.
- [x] Explicit on-form arithmetic relationships with provenance.
- [x] Reviewed-edge gate for default graph traversal.
- [ ] Expand ontology with reviewed statutory definitions, rules, eligibility conditions and exceptions.
- [ ] Persist graph assertions and add governed approval workflow.
- [ ] Interactive graph explorer and lineage panels.
- [ ] Duplicate/entity resolution and graph validation expansion.

## M3 — Form and schedule intelligence
- [x] Extract 87 Form 1040 (2025) line/option fields.
- [x] Capture printed arithmetic and external schedule references.
- [ ] Complete identity, address, filing status, dependent, designee and signature field models.
- [ ] Retrieve, extract and model supporting schedules and their fields.
- [ ] Review and approve form/schedule field inventories and dependencies.

## M4 — Execution
- [ ] Evidence-to-fact mapping and conflict review.
- [ ] Approved rule registry and tax-year selection.
- [ ] Schedule-specific calculation specifications and regression tests.
- [ ] Graph-driven dependency execution, blocked reasons and output lineage.

## M5 — Product and governance
- [x] React/TypeScript workspace and API-backed source/form/graph pages.
- [ ] Evidence review, ontology studio and calculation workbench.
- [ ] Authentication, RBAC, tenant isolation, audit and secure storage.

## M6 — Demonstration and deployment
- [ ] Synthetic end-to-end tax scenarios.
- [ ] Security/privacy tests, CI and deployment runbook.
- [ ] Tax-professional review before any filing-oriented claims.
