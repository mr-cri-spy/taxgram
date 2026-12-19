# Current Capabilities and Gaps

## Implemented

- Typed source, taxpayer fact, graph node and graph edge domain models.
- Append-only in-memory and SQLAlchemy source registry/review history.
- Official-host bounded PDF retrieval and content-addressed local storage.
- Batch IRS source ingestion orchestration and CLI with per-document outcomes.
- Idempotent source registration and persisted retrieval timestamp/SHA-256 metadata; changed bytes require a new source version.
- Initial Alembic source registry migration.
- Twelve discovered 2025 IRS source candidates: Form 1040, instructions and ten core supporting schedules.
- 87 extracted Form 1040 (2025) line/option fields with explicitly printed arithmetic dependencies.
- Starter 2025 individual-tax ontology with 21 source-scoped concepts and REPORTED_ON mappings.
- In-memory candidate graph with 1 source node, 87 field nodes, 21 concept nodes and provenance-bearing extracted edges.
- Tax-year-aware graph traversal; unreviewed edges are excluded by default.
- APIs for source candidates, Form 1040 fields, ontology, graph snapshots and candidate/reviewed traversal.
- React workspace with source library, Form 1040 Explorer and graph dependency/ontology lineage views.
- Deterministic Decimal calculation foundation with missing/unverified-input blocking tests.

## Not implemented yet

- Execution of the batch retrieval command against all twelve IRS sources and human approval of the resulting artifacts.
- Durable extracted text, page/line spans and extraction confidence.
- Full Form 1040 identity, address, filing status, dependent, third-party designee and signature fields.
- Human review and approval of the extracted form catalog, ontology and graph assertions.
- Extraction and field modeling for supporting schedules and their instructions.
- Full ontology with statutory definitions, eligibility rules, thresholds, exceptions and reviewed temporal applicability.
- Persisted graph repository and interactive spatial graph canvas.
- Evidence upload, extraction, taxpayer workspace or human-review UI.
- Complete graph-driven schedule calculations and Form 1040 execution.
- Production authentication, RBAC, tenant isolation, security review and deployment.

## Trust statement

The source candidates are discovered, not retrieved or approved. The graph and ontology are extracted candidate snapshots, not approved tax knowledge. All current graph edges and concepts are unreviewed and excluded from default execution traversal. No full return calculation or filing-ready output is claimed.
