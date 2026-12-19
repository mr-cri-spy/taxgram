# TaxGram Architecture

## Product boundary

TaxGram is exclusively a US tax-domain intelligence platform. Its core objects are taxpayer facts, evidence, tax concepts, IRS sources, tax rules, forms, schedules, form fields, calculations, validations and audit events.

## Layers

1. **Source authority:** immutable source artifacts, versions, hashes, retrieval metadata, tax-year applicability and review state.
2. **Evidence and facts:** taxpayer-scoped assertions, extracted values, source location, confidence, verification and conflict state.
3. **Ontology:** canonical tax concepts, aliases, typed relationships and year-aware form/field mappings.
4. **Knowledge graph:** versioned nodes and edges with provenance, temporal validity and traversal.
5. **Rule selection:** approved tax-year and as-of selection; no implicit year fallback.
6. **Deterministic execution:** allow-listed calculation specifications using Decimal arithmetic.
7. **Validation and lineage:** dependency completeness, arithmetic and source trace.
8. **Review and output:** human approval, audit events and controlled form output.

## Initial technical choices

- Python 3.11+, FastAPI and typed domain models.
- PostgreSQL as the planned transactional system of record.
- Object storage as the planned encrypted source-document store.
- A graph adapter boundary; in-memory graph for the first vertical slice. Select persistent RDF or property-graph storage only after query, governance and operational benchmarks.
- React + TypeScript frontend planned for the product shell and graph explorer.
- Background ingestion workers introduced when source and evidence processing requires asynchronous execution.

## Core invariants

- Every rule and material graph edge must cite one or more source records.
- Tax-year mismatches block execution.
- Missing, unknown, not-applicable, explicit zero and conflicting are distinct.
- LLM outputs are proposals until verified and approved.
- Final arithmetic is deterministic and versioned.
- Every output must have an execution and provenance trace.
- Synthetic data only in public demos and CI.
