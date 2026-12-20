# TaxGram Implementation Roadmap

## M0 — Repository foundation
- [x] Independent TaxGram package and API namespace.
- [x] Typed source, fact, graph node and edge models.
- [x] Tax-year-filtered traversal with reviewed-edge gate.
- [x] Decimal deterministic calculation foundation.
- [x] Source governance, bounded PDF retrieval, content-addressed storage and source persistence.

## M1 — IRS source intelligence (in progress)
- [x] Register Form 1040 and instructions as 2025 source candidates.
- [x] Add twelve core 2025 supporting schedules to the source registry.
- [x] Bounded official HTTPS PDF retrieval and content-addressed local artifact store.
- [x] SQLAlchemy source repository and Alembic source/extraction migrations.
- [x] Batch ingestion CLI and retrieval hash/timestamp persistence.
- [x] Page-level pypdf extraction and content-addressed text sidecars.
- [x] Append-only extraction-run metadata with explicit OCR-needed states.
- [ ] Execute retrieval/extraction against all 14 candidates and reconcile failures.
- [ ] OCR scanned pages and independently review source versions and completeness.
- [ ] Managed PostgreSQL, encrypted object storage and background extraction workers.
- [ ] Semantic extraction and source coverage/freshness reports.

## M2 — Ontology and graph (in progress)
- [x] Candidate Form 1040 source node and 189 field nodes.
- [x] Candidate Schedule 1 source node and 71 field nodes.
- [x] Candidate Schedule 1-A source node and 52 field nodes.
- [x] Candidate Schedule 2 source node and 59 field nodes.
- [x] Candidate Schedule 3 source node and 35 field nodes.
- [x] Candidate Schedule A source node and 30 field nodes.
- [x] Candidate Schedule C source node and 71 field nodes.
- [x] Candidate Schedule D source node and 49 field nodes.
- [x] Candidate Schedule E source node and 147 field nodes.
- [x] Candidate Schedule B source node and 12 field nodes.
- [x] Candidate Schedule 8812 source node and 33 field nodes.
- [x] Candidate Schedule SE source node and 25 field nodes.
- [x] Candidate Schedule F source node and 84 field nodes.
- [x] Starter ontology with 21 source-scoped concepts and field mappings.
- [x] Explicit on-form arithmetic relationships with provenance.
- [x] Candidate mappings from Schedule 1 lines 10 and 26 to Form 1040 lines 8 and 10.
- [x] Candidate mapping from Schedule 1-A line 38 to Form 1040 line 13b and input lineage from Form 1040 line 11b.
- [x] Candidate mappings from Schedule 2 lines 3 and 21 to Form 1040 lines 17 and 23.
- [x] Candidate mappings from Schedule 3 lines 8 and 15 to Form 1040 lines 20 and 31.
- [x] Candidate mapping from Schedule A line 17 to Form 1040 line 12e and input lineage from Form 1040 line 11b.
- [x] Candidate mapping from Schedule C line 31 to Schedule 1 line 3, with at-risk caveat.
- [x] Candidate mappings from Schedule D lines 16/21 to Form 1040 line 7a, with gain/loss conditions.
- [x] Candidate mapping from Schedule E line 41 to Schedule 1 line 5.
- [x] Candidate mappings from Schedule B lines 4 and 6 to Form 1040 lines 2b and 3b.
- [x] Candidate mappings from Schedule 8812 lines 14 and 27 to Form 1040 lines 19 and 28, with upstream source edges.
- [x] Candidate mappings from Schedule SE lines 12 and 13 to Schedule 2 line 4 and Schedule 1 line 15.
- [x] Candidate mappings from Schedule F line 34 to Schedule 1 line 6 and Schedule SE line 1a.
- [x] Reviewed-edge gate for default graph traversal.
- [ ] Expand ontology with reviewed statutory definitions, rules, eligibility conditions and exceptions.
- [ ] Persist graph assertions and add governed approval workflow.
- [ ] Interactive graph explorer and lineage panels.
- [ ] Duplicate/entity resolution and graph validation expansion.

## M3 — Form and schedule intelligence
- [x] Extract 189 Form 1040 (2025) fields across both pages.
- [x] Extract 71 Schedule 1 (2025) fields across both pages.
- [x] Extract 52 Schedule 1-A (2025) fields across both pages.
- [x] Extract 59 Schedule 2 (2025) fields across both pages.
- [x] Extract 35 Schedule 3 (2025) fields across its page.
- [x] Extract 30 Schedule A (2025) fields across its page.
- [x] Extract 71 Schedule C (2025) fields across both pages.
- [x] Extract 49 Schedule D (2025) fields across both pages.
- [x] Extract 147 Schedule E (2025) fields across both pages.
- [x] Extract 12 Schedule B (2025) fields.
- [x] Extract 33 Schedule 8812 (2025) fields across both pages.
- [x] Extract 25 Schedule SE (2025) fields across both pages.
- [x] Extract 84 Schedule F (2025) fields across both pages.
- [x] Capture printed arithmetic and cross-form output references.
- [ ] Retrieve, extract and model remaining supporting schedules and their fields.
- [ ] Review and approve form/schedule field inventories and dependencies.

## M4 — Execution
- [ ] Evidence-to-fact mapping and conflict review.
- [ ] Approved rule registry and tax-year selection.
- [ ] Schedule-specific calculation specifications and regression tests.
- [ ] Graph-driven dependency execution, blocked reasons and output lineage.

## M5 — Product and governance
- [x] React/TypeScript workspace and API-backed source/form/graph pages.
- [x] Form 1040, Schedule 1, Schedule 1-A, Schedule 2, Schedule 3, Schedule A, Schedule B, Schedule C, Schedule D, Schedule E, Schedule F, Schedule SE and Schedule 8812 field explorer pages.
- [ ] Evidence review, ontology studio and calculation workbench.
- [x] OIDC RS256/JWKS token verification and verified principal mapping.
- [x] Tenant, taxpayer and role authorization policy primitives.
- [x] Protected identity probe and gated taxpayer PDF upload API (disabled by default; durable storage required).
- [ ] Apply authentication and resource-derived tenant/taxpayer checks to evidence listing, fact review, calculation and return APIs.
- [ ] Database row-level tenant isolation, encrypted durable storage, key management, malware scanning, audit, retention and independent security review.

## M6 — Demonstration and deployment
- [ ] Synthetic end-to-end tax scenarios.
- [x] CI test/migration/frontend/container build and read-only demo deployment runbook/blueprint (not deployed).
- [ ] Production deployment with persistent database and storage, configured OIDC provider and security acceptance.
- [ ] Tax-professional review before any filing-oriented claims.
