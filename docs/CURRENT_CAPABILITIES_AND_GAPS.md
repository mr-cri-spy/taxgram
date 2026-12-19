# Current Capabilities and Gaps

## Implemented in the current TaxGram foundation

- Domain models for source records, graph nodes/edges and taxpayer facts.
- Append-only in-memory and SQLAlchemy source registry/review history.
- Source lifecycle transition validation, including retrieval hash and reviewer rationale gates.
- Candidate 2025 Form 1040 and instructions metadata from the uploaded source register; candidates remain unverified.
- Bounded HTTPS PDF fetcher with official-host redirect validation, content-type checks and byte limits.
- Content-addressed local PDF storage with SHA-256 integrity checks and atomic writes.
- Initial Alembic migration and SQLite-tested SQLAlchemy source repository.
- FastAPI health, graph snapshot, graph traversal and source-candidate APIs.
- React/TypeScript workspace with API-backed overview and source library, plus honest empty states for graph and calculation capabilities.
- Responsive navigation, loading/error states and CI frontend build.
- Unit and API tests.

## Not implemented yet

- A completed TaxGram retrieval and independent review of the candidate IRS documents.
- Managed encrypted object storage and extraction workers.
- Full ontology and 2025 Form 1040 field mapping.
- Visual graph rendering and persisted graph repository.
- Evidence upload, extraction, taxpayer workspace or human-review UI.
- Full schedule calculations and complete Form 1040 automation.
- Multi-tenant authentication, authorization and production-grade security.
- Hosted deployment and acceptance.

## Trust statement

The graph and active source registry are empty by design. Candidate URLs are not represented as retrieved or verified documents. No IRS authority, tax threshold, tax calculation or form-field dependency is fabricated or represented as verified. The current implementation is a foundation slice, not a tax preparation product or filing-ready engine.
