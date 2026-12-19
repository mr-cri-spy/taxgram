# Current Capabilities and Gaps

## Implemented

- Typed source, taxpayer fact, graph node and graph edge domain models.
- Append-only in-memory and SQLAlchemy source registry/review history.
- Official-host bounded PDF retrieval and content-addressed local storage.
- Batch IRS source ingestion orchestration and CLI with per-document outcomes.
- Idempotent source registration and persisted retrieval timestamp/SHA-256 metadata; changed bytes require a new source version.
- Page-level pypdf extraction with one-based page provenance, text counts and explicit OCR-needed states.
- Content-addressed JSON extraction artifacts and append-only SQL extraction-run history.
- Twelve discovered 2025 IRS source candidates: Form 1040, instructions and ten core supporting schedules.
- 189 extracted Form 1040 (2025) fields covering tax period, special filing indicators, taxpayer/spouse identity and address, filing status, digital assets, four dependent columns, return lines, third-party designee, signatures and paid preparer.
- Explicit arithmetic dependencies printed on Form 1040; cross-form references remain external.
- Starter 2025 individual-tax ontology with 21 source-scoped concepts and REPORTED_ON mappings.
- In-memory candidate graph with 1 source node, 189 field nodes, 21 concept nodes and provenance-bearing extracted edges.
- Tax-year-aware graph traversal; unreviewed edges are excluded by default.
- APIs for source candidates, Form 1040 fields, ontology, graph snapshots and candidate/reviewed traversal.
- React workspace with source library, Form 1040 Explorer and graph dependency/ontology lineage views.
- Deterministic Decimal calculation foundation with missing/unverified-input blocking tests.

## Not implemented yet

- Execution of the batch retrieval/extraction command against all twelve IRS sources and human approval of the resulting artifacts.
- OCR for scanned pages and semantic extraction of schedules, instructions, tax rules and source locators.
- Human review and approval of the extracted form catalog, ontology and graph assertions.
- Full ontology with statutory definitions, eligibility rules, thresholds, exceptions and reviewed temporal applicability.
- Persisted graph repository and interactive spatial graph canvas.
- Evidence upload, extraction, taxpayer workspace or human-review UI.
- Complete graph-driven schedule calculations and Form 1040 execution.
- Production authentication, RBAC, tenant isolation, security review and deployment.

## Trust statement

The source candidates are discovered, not retrieved or approved. The graph and ontology are extracted candidate snapshots, not approved tax knowledge. All current graph edges and concepts are unreviewed and excluded from default execution traversal. No full return calculation or filing-ready output is claimed.
