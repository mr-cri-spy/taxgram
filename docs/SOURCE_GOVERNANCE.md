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

## Scope

The current implementation is an in-memory registry prototype. It does not yet store original PDF bytes, persist source metadata to PostgreSQL, run extraction workers, validate PDF content, or independently establish legal authority. Those capabilities remain in the roadmap.
