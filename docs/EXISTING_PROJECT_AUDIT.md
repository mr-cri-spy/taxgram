# Existing Project Audit — DragData ZIP

## Scope and evidence

Audited the uploaded `dragdata-main.zip` archive (415 archive entries) by inspecting its README, architecture/status/source-register documentation, Python package layout, frontend layout, ontology files, tests and deployment configuration. This is an archive-based audit; no private taxpayer documents are part of the archive review.

## Existing architecture

- Backend: Python package `dragdata`, FastAPI, Pydantic, SQLAlchemy, PostgreSQL driver, NetworkX, RDFLib and document extraction libraries.
- Frontend: React, TypeScript and Vite with graph, ontology, lineage, review and admin pages.
- Knowledge model: tax concepts, source documents, form/version/field objects, rules, calculations, evidence, typed relationships and bitemporal assertions.
- Calculation: deterministic tax operations with explicit supported-scope boundaries and IRS tax-table assets for 2024/2025.
- Governance: source registry, source verification, rule governance, privacy/security documentation and Foundry export contracts.
- Delivery: Docker, Render blueprint, GitHub Actions, synthetic scenarios and reviewer acceptance scripts.

## Reuse matrix

| Capability | Decision | Reason / condition |
|---|---|---|
| Tax ontology and temporal graph semantics | Reuse after refactoring | Strong tax-specific concepts; isolate stable domain contracts and versioning. |
| Source registry and provenance | Reuse after refactoring | Preserve authority classification and append-only review history. |
| Deterministic calculation catalogue | Reuse selectively | Port only tested, source-backed, tax-year-scoped operations. |
| Form 1040 mappings and IRS tax tables | Reuse after verification | Preserve year-specific assets, source hashes and test coverage. |
| Evidence extraction | Reuse after refactoring | Keep original documents private and add explicit human review. |
| FastAPI patterns and API security utilities | Reuse selectively | Re-establish TaxGram API contracts and security threat model. |
| React design system and graph UI | Reuse after refactoring | Retain useful interaction patterns; replace DataGram-specific navigation and naming. |
| DataGram generic connectors / MCP / domain packs | Replace or defer | Not central to a tax-only platform; avoid generic enterprise scope creep. |
| Foundry export integration | Defer | Keep optional adapter; no tenant acceptance is evidenced. |
| Deployment and CI | Reuse after refactoring | Preserve reproducible checks; do not inherit claims of production readiness. |

## Verified gaps from project documentation

The source project documents limited synthetic 2024/2025 Form 1040 calculation scope, evidence totals for some supporting schedules, outstanding tax-professional review, outstanding production identity/tenant/security controls, incomplete manual UI acceptance, and no live Foundry tenant deployment. These are not treated as completed TaxGram capabilities.

## Baseline test attempt

The local environment had pytest, FastAPI, Pydantic, NetworkX, RDFLib, SQLAlchemy and HTTPX installed. Full test collection failed because the optional `pyshacl` dependency was absent. A run excluding the one directly failing test file exceeded the execution time limit after reporting two test failures before timeout. Therefore no clean full-suite pass is claimed. Re-run in CI with the declared development dependencies before accepting migrated code.
