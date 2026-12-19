# Source Governance

## Source lifecycle

A source is registered in the `discovered` state. Its original document bytes are stored separately from metadata. The registry records the canonical URI, document category, applicable tax years, publication/revision dates, retrieval timestamp, content SHA-256 and extraction/verification state.

Review events are append-only. The supported path is:

`discovered → extracted → source_verified → reviewed`

A source may also be marked unavailable or rejected. A source can be used as an approved source for a tax year only after it has a `reviewed` event and that year is explicitly in its applicability set.

## Verification gates

- `source_verified` requires a retrieval timestamp and SHA-256 content digest.
- `reviewed` requires a named reviewer and written rationale.
- Invalid state transitions are rejected.
- Review event IDs are unique and event timestamps cannot move backwards.
- A source cannot be registered directly as reviewed; it must pass the lifecycle.

## Implemented

- In-memory append-only source registry.
- SQLAlchemy source metadata and review-event repository.
- Alembic source-registry migration.
- Candidate IRS source registry for the 2025 Form 1040 family.
- Bounded HTTPS PDF fetcher with official-host redirect validation, MIME/PDF checks and maximum-size limits.
- Content-addressed local PDF store with SHA-256 integrity checks and atomic writes.

## Not yet implemented

- Automated batch retrieval of all candidate sources.
- Durable synchronization of fetched document metadata into the SQLAlchemy repository.
- Managed encrypted object storage, production PostgreSQL operations and background extraction workers.
- Human approval of retrieved documents and their extracted contents.
- Legal/tax authority review. A technically valid IRS PDF and matching hash do not by themselves approve an interpretation or calculation rule.
