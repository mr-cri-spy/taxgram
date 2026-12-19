# Current Capabilities and Gaps

## Implemented in the current TaxGram foundation

- Domain models for source records, graph nodes/edges and taxpayer facts.
- Append-only in-memory and SQLAlchemy source registry/review history.
- Official-host bounded PDF retrieval and content-addressed local storage.
- Initial Alembic source registry migration.
- Candidate 2025 Form 1040 source metadata and 71 extracted line-level fields.
- Form 1040 on-form arithmetic dependencies with external schedule references kept unresolved.
- Starter 2025 individual-tax ontology with 21 source-scoped concepts, source-derived descriptions, categories, aliases and REPORTED_ON mappings.
- In-memory candidate graph with 1 source node, 71 field nodes, 21 tax-concept nodes and provenance-bearing extracted edges.
- Graph validation and tax-year-aware traversal; unreviewed edges are excluded by default.
- API endpoints for source candidates, form fields, ontology, graph snapshots and reviewed/candidate upstream traversal.
- React workspace with source library, Form 1040 Explorer and graph dependency/ontology lineage views.
- Deterministic Decimal calculation foundation and tests.

## Not implemented yet

- Retrieval, hashing and human approval of the actual IRS PDF source documents.
- Managed encrypted object storage and background ingestion workers.
- Full Form 1040 identity, filing status, dependent and signature fields.
- Human review and approval of the extracted form catalog, ontology and graph assertions.
- Full ontology with statutory definitions, eligibility rules, tax thresholds, exceptions and referenced schedule ingestion.
- Persisted graph repository and interactive spatial graph canvas.
- Evidence upload, extraction, taxpayer workspace or human-review UI.
- Full schedule calculations and complete Form 1040 automation.
- Multi-tenant authentication, authorization, production security and hosted deployment.

## Trust statement

The graph and ontology are extracted candidate snapshots, not approved tax knowledge. All current graph edges and concepts are unreviewed and excluded from default execution traversal. No tax threshold, tax calculation or cross-form dependency is fabricated or represented as verified.
