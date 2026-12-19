# TaxGram

**TaxGram is a source-backed US tax intelligence and knowledge graph platform.** It models tax concepts, forms, fields, rules, evidence and deterministic calculations as linked, year-aware knowledge with provenance and explainable execution.

This repository is the independent TaxGram product. The uploaded DragData project is treated as an engineering reference and migration source, not as a project to overwrite. Existing DragData capabilities are being audited and selectively ported behind TaxGram's own domain and API boundaries.

## Current implementation

- Typed source, fact, node and relationship models.
- Append-only source review events with controlled verification transitions.
- Candidate 2025 Form 1040 and instructions metadata, explicitly marked discovered rather than verified.
- Bounded official-source PDF retrieval with redirect host checks, content validation and content-addressed local storage.
- SQLAlchemy source metadata and review-event repository.
- Initial Alembic migration for source records and append-only review history.
- Explicit fact states; missing and unknown are never silently converted to zero.
- Tax-year-filtered graph traversal and provenance checks.
- Decimal deterministic calculations that require verified facts.
- FastAPI health and graph traversal API.
- Tests for source governance, safe retrieval, SQL persistence and calculation blocking.

**Important:** candidate source metadata is not the same as a retrieved, verified source. The graph and active source registry remain empty until source documents are retrieved and reviewed.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
pytest -q
uvicorn taxgram.api:app --reload
```

For database migrations, set `DATABASE_URL` and run `alembic upgrade head`.

## Trust boundaries

LLMs may propose extraction, ontology and relationship candidates. They do not approve authoritative tax knowledge and do not calculate final tax amounts. Tax rules require source verification and governed approval; calculations use deterministic, versioned code. Demonstrations must use synthetic data only.

## Project documents

- [Existing project audit](docs/EXISTING_PROJECT_AUDIT.md)
- [Architecture](docs/TAXGRAM_ARCHITECTURE.md)
- [Source governance](docs/SOURCE_GOVERNANCE.md)
- [IRS source coverage](docs/IRS_SOURCE_COVERAGE.md)
- [Persistence and migrations](docs/PERSISTENCE_AND_MIGRATIONS.md)
- [Reuse and migration plan](docs/REUSE_AND_MIGRATION_PLAN.md)
- [Implementation roadmap](docs/IMPLEMENTATION_ROADMAP.md)
- [Current capabilities and gaps](docs/CURRENT_CAPABILITIES_AND_GAPS.md)
