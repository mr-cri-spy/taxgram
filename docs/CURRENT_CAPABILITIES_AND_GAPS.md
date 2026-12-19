# Current Capabilities and Gaps

## Implemented in the current TaxGram foundation

- Domain models for source records, graph nodes/edges and taxpayer facts.
- HTTPS and SHA-256 format validation for source metadata.
- Append-only in-memory source registry and source review events.
- Explicit source lifecycle and review transition validation.
- Candidate 2025 Form 1040 and instructions metadata from the uploaded source register; candidates are not marked verified.
- Bounded HTTPS PDF fetcher with official-host redirect validation, content-type checks and byte limits.
- Content-addressed local PDF storage with SHA-256 integrity checks and atomic writes.
- Explicit fact-state validation.
- In-memory graph with tax-year and date-filtered upstream traversal.
- Graph provenance checks.
- Decimal deterministic sum/subtract engine that accepts verified facts and blocks missing, unknown, conflicting and unverified inputs.
- FastAPI health, graph snapshot and upstream traversal endpoints.
- Unit and API tests.

## Not implemented yet

- Persistent PostgreSQL repositories and migrations.
- A completed TaxGram retrieval of the candidate IRS documents and independent source review.
- Encrypted managed object storage and background ingestion workers.
- Full ontology and 2025 Form 1040 field mapping.
- Evidence upload, extraction, taxpayer workspace or human-review UI.
- Full schedule calculations and complete Form 1040 automation.
- Multi-tenant authentication, authorization and production-grade security.
- React application, deployment and hosted acceptance.

## Trust statement

The graph and source registry are empty by design. Candidate URLs are not represented as retrieved or verified documents. No IRS authority, tax threshold, tax calculation or form-field dependency is fabricated or represented as verified. The current implementation is a foundation slice, not a tax preparation product or filing-ready engine.
