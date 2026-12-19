# TaxGram

**TaxGram is a source-backed US tax intelligence and knowledge graph platform.** It models tax concepts, forms, fields, rules, evidence and deterministic calculations as linked, year-aware knowledge with provenance and explainable execution.

This repository is the independent TaxGram product. The uploaded DragData project is treated as an engineering reference and migration source, not as a project to overwrite. Existing DragData capabilities are being audited and selectively ported behind TaxGram's own domain and API boundaries.

## Current implementation

- Typed source, fact, node and relationship models.
- HTTPS-only source URI validation and SHA-256 metadata validation.
- Append-only source review events with controlled verification transitions.
- Initial 2025 Form 1040 and instructions source candidates, explicitly marked discovered rather than verified.
- Bounded official-source PDF retrieval with redirect host checks, content-type and size validation.
- Content-addressed PDF storage with integrity re-checks and atomic writes.
- Explicit fact states; missing and unknown are never silently converted to zero.
- Tax-year-filtered graph traversal and provenance checks.
- Decimal-based deterministic sum and subtract operations that require verified facts.
- A minimal FastAPI health and graph traversal API.
- Tests for source validation, source governance, safe retrieval, graph filtering, missing-input blocking and decimal arithmetic.

**Important:** the initial graph and source registry are empty by design. Candidate IRS source metadata is not the same as a retrieved, verified source. No IRS rules or form mappings are silently seeded as verified.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
pytest -q
uvicorn taxgram.api:app --reload
```

API: `GET /health`, `GET /v1/graph`, and `GET /v1/graph/{node_id}/upstream?tax_year=2025`.

## Trust boundaries

LLMs may propose extraction, ontology and relationship candidates. They do not approve authoritative tax knowledge and do not calculate final tax amounts. Tax rules require source verification and governed approval; calculations use deterministic, versioned code. Demonstrations must use synthetic data only.

## Project documents

- [Existing project audit](docs/EXISTING_PROJECT_AUDIT.md)
- [Architecture](docs/TAXGRAM_ARCHITECTURE.md)
- [Source governance](docs/SOURCE_GOVERNANCE.md)
- [IRS source coverage](docs/IRS_SOURCE_COVERAGE.md)
- [Reuse and migration plan](docs/REUSE_AND_MIGRATION_PLAN.md)
- [Implementation roadmap](docs/IMPLEMENTATION_ROADMAP.md)
- [Current capabilities and gaps](docs/CURRENT_CAPABILITIES_AND_GAPS.md)
