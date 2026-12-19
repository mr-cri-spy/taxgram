# Current Capabilities and Gaps

## Implemented in this initial TaxGram commit

- Domain models for source records, graph nodes/edges and facts.
- HTTPS and SHA-256 format validation for source metadata.
- Explicit fact-state validation.
- In-memory graph with tax-year and date-filtered upstream traversal.
- Graph provenance checks.
- Decimal deterministic sum/subtract engine with missing, unknown, conflict and unsupported states.
- FastAPI health, graph snapshot and upstream traversal endpoints.

## Not implemented yet

- Persistent PostgreSQL repositories and migrations.
- Original IRS document storage or ingestion workers.
- Verified IRS source corpus inside TaxGram.
- Full ontology and 2025 Form 1040 field mapping.
- Evidence upload, extraction, taxpayer workspace or human-review UI.
- Full schedule calculations and complete Form 1040 automation.
- Multi-tenant authentication, authorization and production-grade security.
- React application, deployment and hosted acceptance.

## Trust statement

The initial graph is empty by design. No IRS authority, tax threshold, tax calculation or form-field dependency is fabricated or represented as verified. The current implementation is a foundation slice, not a tax preparation product or filing-ready engine.
