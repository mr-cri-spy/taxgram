# TaxGram

**TaxGram is a source-backed US tax intelligence and knowledge graph platform.** It models tax concepts, forms, fields, rules, evidence and deterministic calculations as linked, year-aware knowledge with provenance and explainable execution.

This repository is the independent TaxGram product. The uploaded DragData project is treated as an engineering reference and migration source, not as a project to overwrite. Existing DragData capabilities are being audited and selectively ported behind TaxGram's own domain and API boundaries.

## Current implementation

- Typed source, fact, node and relationship models.
- Append-only source review events with controlled verification transitions.
- Candidate 2025 Form 1040 and instructions metadata, explicitly marked discovered rather than verified.
- Bounded official-source PDF retrieval with redirect host checks, content validation and content-addressed local storage.
- SQLAlchemy source metadata and review-event repository with an Alembic migration.
- FastAPI health, graph, 2025 source-candidate and Form 1040 field-catalog APIs.
- Extracted 71-line-field Form 1040 (2025) catalog with only explicit on-form arithmetic dependencies.
- Responsive React/TypeScript workspace with overview, IRS source library, Form 1040 Explorer, graph explorer, calculation workbench and trust architecture views.
- Dashboard, source library and Form 1040 Explorer consume live API responses; unimplemented tax capabilities are clearly shown as empty or planned.

## Quick start

Backend:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
uvicorn taxgram.api:app --reload
```

Frontend (in a second terminal):

```bash
cd frontend
npm install
npm run dev
```

For database migrations, set `DATABASE_URL` and run `alembic upgrade head`.

## Trust boundaries

LLMs may propose extraction, ontology and relationship candidates. They do not approve authoritative tax knowledge and do not calculate final tax amounts. Tax rules require source verification and governed approval; calculations use deterministic, versioned code. Demonstrations must use synthetic data only.

## Project documents

- [Form 1040 (2025) field catalog](docs/FORM1040_2025_FIELD_CATALOG.md)
- [Existing project audit](docs/EXISTING_PROJECT_AUDIT.md)
- [Architecture](docs/TAXGRAM_ARCHITECTURE.md)
- [Source governance](docs/SOURCE_GOVERNANCE.md)
- [IRS source coverage](docs/IRS_SOURCE_COVERAGE.md)
- [Persistence and migrations](docs/PERSISTENCE_AND_MIGRATIONS.md)
- [Reuse and migration plan](docs/REUSE_AND_MIGRATION_PLAN.md)
- [Implementation roadmap](docs/IMPLEMENTATION_ROADMAP.md)
- [Current capabilities and gaps](docs/CURRENT_CAPABILITIES_AND_GAPS.md)
