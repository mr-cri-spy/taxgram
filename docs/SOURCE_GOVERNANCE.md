# Source Governance

## Source lifecycle

A source is registered in the discovered state. Its original document bytes are stored separately from metadata. The registry records canonical URI, category, tax-year applicability, publication/revision dates, retrieval timestamp, content SHA-256, extraction status and verification status.

Review events and extraction runs are append-only. The source approval path is:

discovered → extracted → source_verified → reviewed

Retrieval and text extraction do not automatically approve a source. A source is usable for a tax year only after a reviewed event and explicit tax-year applicability.

## Verification gates

- source_verified requires a retrieval timestamp and SHA-256 content digest.
- reviewed requires a named reviewer and written rationale.
- Invalid state transitions are rejected.
- Review event IDs are unique and event timestamps cannot move backwards.
- A repeated retrieval must match the stored digest. A changed PDF requires a new versioned source ID.
- Extraction requires the source PDF hash to match the retrieved artifact.
- Extraction history records source hash, extraction hash, page count, character count, storage key, extractor version and timestamp.
- OCR-required pages remain explicitly flagged; blank text is never replaced with guessed content.

## Implemented

- In-memory append-only source registry.
- SQLAlchemy source metadata and review-event repository.
- Idempotent candidate registration with source-identity drift checks.
- Persisted retrieval timestamp and SHA-256.
- Bounded HTTPS PDF fetcher and content-addressed local PDF store.
- Page-level pypdf extraction and content-addressed JSON sidecar store.
- Append-only extraction-run table and current extraction-status metadata.
- Batch ingestion CLI that retrieves and extracts documents without approving source authority.

## Not yet implemented

- OCR for scanned pages.
- Semantic document parsing, form field extraction and confidence scoring.
- Human approval of retrieved documents and extracted contents.
- Managed encrypted object storage, production PostgreSQL operations and background workers.
- Legal/tax authority review. A technically valid IRS PDF and matching hash do not by themselves approve an interpretation or calculation rule.
