# Current Capabilities and Gaps

## Implemented in the current TaxGram foundation

- Domain models for source records, graph nodes/edges and taxpayer facts.
- Append-only in-memory and SQLAlchemy source registry/review history.
- Source lifecycle transition validation, including retrieval hash and reviewer rationale gates.
- Candidate 2025 Form 1040 and instructions metadata from the uploaded source register; candidates remain unverified.
- Bounded HTTPS PDF fetcher with official-host redirect validation, content-type checks and byte limits.
- Content-addressed local PDF storage with SHA-256 integrity checks and atomic writes.
- Initial Alembic migration and SQLite-tested SQLAlchemy source repository.
- FastAPI health, graph snapshot, graph traversal, source-candidate and Form 1040 field-catalog APIs.
- Extracted 71 line-level Form 1040 (2025) fields with source/page/line provenance and explicitly printed on-form arithmetic dependencies.
- Form 1040 Explorer UI with field search and external-reference visibility.
- Responsive workspace with API-backed overview/source library, loading/error states and honest empty states for unimplemented graph/calculation features.
- Unit and API tests.

## Not implemented yet

- A completed TaxGram retrieval and independent review of the candidate IRS documents.
- Managed encrypted object storage and extraction workers.
- Complete Form 1040 field model, including taxpayer identity, filing status, dependents and signature sections.
- Human review and approval of the extracted Form 1040 field catalog and dependency map.
- Full ontology, referenced schedule ingestion and reviewed cross-form relationships.
- Visual graph rendering and persisted graph repository.
- Evidence upload, extraction, taxpayer workspace or human-review UI.
- Full schedule calculations and complete Form 1040 automation.
- Multi-tenant authentication, authorization and production-grade security.
- Hosted deployment and acceptance.

## Trust statement

The graph and active source registry are empty by design. Candidate URLs are not represented as retrieved or verified documents. The extracted field catalog is not reviewed or calculation-ready. No IRS authority, tax threshold, tax calculation or cross-form dependency is fabricated or represented as verified. The current implementation is a foundation slice, not a tax preparation product or filing-ready engine.
