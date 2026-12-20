# TaxGram

**TaxGram is a source-backed US tax intelligence and knowledge graph platform.** It models tax concepts, forms, fields, rules, evidence and deterministic calculations as linked, year-aware knowledge with provenance and explainable execution.

This repository is the independent TaxGram product. The uploaded DragData project is treated as an engineering reference and migration source, not as a project to overwrite.

## Current implementation

- Typed source, fact, node and relationship models.
- Governed source review lifecycle, official-source PDF retrieval and content-addressed storage.
- SQLAlchemy source metadata, append-only review history and append-only extraction-run history.
- Fourteen 2025 IRS source candidates: Form 1040, instructions and twelve core supporting schedules.
- Batch retrieval plus page-level PDF text extraction with OCR-needed states.
- Candidate Form 1040 catalog with 189 fields across identity, filing status, dependents, return lines, third-party designee, signature and paid-preparer sections.
- Candidate Schedule 1 catalog with 73 fields, including taxpayer identity header and additional-income/adjustment fields.
- Candidate Schedule 1-A catalog with 52 fields for tips, overtime, passenger-vehicle loan interest and the enhanced senior deduction.
- Candidate Schedule 2 catalog with 62 fields, including taxpayer identity header, reserved line 10, additional taxes, recaptures and tax totals.
- Candidate Schedule 3 catalog with 35 fields for nonrefundable credits, refundable credits and other payments.
- Candidate Schedule A catalog with 30 fields for medical, SALT, mortgage interest, charity and other itemized deductions.
- Candidate Schedule C catalog with 71 fields for sole-proprietor business income, expenses, COGS and vehicle information.
- Candidate Schedule D catalog with 49 fields for short-term/long-term capital gains, losses, carryovers and tax worksheet indicators.
- Candidate Schedule E catalog with 147 fields for rental/royalty, partnership, S corporation, estate, trust and REMIC income/loss.
- Candidate Schedule B catalog with 12 fields for interest, ordinary dividends and foreign account/trust disclosures.
- Candidate Schedule 8812 catalog with 33 fields for child tax credit, other dependent credit and additional child tax credit.
- Candidate Schedule SE catalog with 25 fields for self-employment tax and the half-SE-tax deduction.
- Candidate Schedule F catalog with 84 fields for cash/accrual farm income, expenses and net farm profit/loss.
- Starter US individual-tax ontology with 21 source-scoped Form 1040 concepts and field mappings.
- Candidate knowledge graph with 13 IRS source nodes, 857 form-field nodes and 21 concept nodes.
- Explicit cross-form lineage connects Form 1040, Schedules 1, 1-A, 2, 3, A, B, C, D, E, F, SE and 8812 using printed tax-year-specific destinations.
- Default graph traversal excludes unreviewed edges; candidate traversal requires explicit opt-in.
- FastAPI APIs for source candidates, Form 1040 fields, Schedule 1, Schedule 1-A, Schedule 2, Schedule 3, Schedule A, Schedule B, Schedule C, Schedule D, Schedule E, Schedule F, Schedule SE and Schedule 8812 fields, ontology and graph snapshots/traversal.
- React/TypeScript workspace with source library, Form 1040 explorer, Schedule 1, Schedule 1-A, Schedule 2, Schedule 3, Schedule A, Schedule B, Schedule C, Schedule D, Schedule E, Schedule F, Schedule SE and Schedule 8812 explorers, graph dependency explorer and calculation guardrails.
- Reviewed graph calculation runtime with evidence-linked rule/version/authority traces.
- Source-versioned tax-table lookup primitive keyed by tax year, filing status and taxable-income interval; the initial golden fixture covers the 2025 Single $42,750–$42,800 row only.
- Persisted, immutable calculation-rule versions with append-only approval/rejection/revocation events; approval requires every cited IRS source to be reviewed for the rule's tax year.

## Quick start

Backend:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
uvicorn taxgram.api:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Apply all migrations before running the batch ingestion/extraction command:

```bash
DATABASE_URL=sqlite+pysqlite:///./taxgram.db alembic upgrade head
DATABASE_URL=sqlite+pysqlite:///./taxgram.db python -m taxgram.cli
```

The command stores original PDFs under TAXGRAM_SOURCE_STORE (default ./data/irs-source-documents) and page-level extracted JSON under TAXGRAM_EXTRACTION_STORE (default ./data/irs-extractions). It persists retrieval and extraction metadata but does not mark documents source-verified or reviewed. Pages without extractable text are flagged for OCR; OCR is not fabricated.

## Trust boundaries

Source candidates are not yet approved. Graph relationships and ontology concepts remain extracted/unreviewed. LLMs may propose extraction and mappings but cannot approve authoritative tax knowledge or calculate final tax amounts. Only reviewed, tax-year-applicable rules and deterministic code may drive tax execution. Demonstrations must use synthetic data only.

## Project documents

- [Form 1040 (2025) field catalog](docs/FORM1040_2025_FIELD_CATALOG.md)
- [Schedule 1 (2025) field catalog](docs/SCHEDULE1_2025_FIELD_CATALOG.md)
- [Schedule 1-A (2025) field catalog](docs/SCHEDULE1A_2025_FIELD_CATALOG.md)
- [Schedule 2 (2025) field catalog](docs/SCHEDULE2_2025_FIELD_CATALOG.md)
- [Schedule 3 (2025) field catalog](docs/SCHEDULE3_2025_FIELD_CATALOG.md)
- [Schedule A (2025) field catalog](docs/SCHEDULEA_2025_FIELD_CATALOG.md)
- [Schedule C (2025) field catalog](docs/SCHEDULEC_2025_FIELD_CATALOG.md)
- [Schedule D (2025) field catalog](docs/SCHEDULED_2025_FIELD_CATALOG.md)
- [Schedule E (2025) field catalog](docs/SCHEDULEE_2025_FIELD_CATALOG.md)
- [Schedule B (2025) field catalog](docs/SCHEDULEB_2025_FIELD_CATALOG.md)
- [Schedule 8812 (2025) field catalog](docs/SCHEDULE8812_2025_FIELD_CATALOG.md)
- [Schedule SE (2025) field catalog](docs/SCHEDULESE_2025_FIELD_CATALOG.md)
- [Schedule F (2025) field catalog](docs/SCHEDULEF_2025_FIELD_CATALOG.md)
- [Ontology starter](docs/ONTOLOGY_STARTER.md)
- [Graph governance](docs/GRAPH_GOVERNANCE.md)
- [Architecture](docs/TAXGRAM_ARCHITECTURE.md)
- [Source governance](docs/SOURCE_GOVERNANCE.md)
- [IRS source coverage](docs/IRS_SOURCE_COVERAGE.md)
- [Persistence and migrations](docs/PERSISTENCE_AND_MIGRATIONS.md)
- [Implementation roadmap](docs/IMPLEMENTATION_ROADMAP.md)
- [Current capabilities and gaps](docs/CURRENT_CAPABILITIES_AND_GAPS.md)
- [Approved evidence fact materialization](docs/FACT_MATERIALIZATION.md)
- [End-to-end delivery plan](docs/END_TO_END_DELIVERY_PLAN.md)
- [Alex 2025/2026 acceptance test](docs/ALEX_2025_2026_ACCEPTANCE.md)
- [Alex persisted graph acceptance](docs/ALEX_PERSISTED_GRAPH_ACCEPTANCE.md)
- [Alex IRS source review](docs/ALEX_SOURCE_REVIEW.md)
- [Calculation rule governance](docs/CALCULATION_RULE_GOVERNANCE.md)
- [IRS tax table ingestion](docs/IRS_TAX_TABLE_INGESTION.md)


## Taxpayer evidence intelligence

TaxGram also has a backend foundation for taxpayer-provided evidence: a tenant/taxpayer-partitioned PDF vault, page-level text provenance, durable fact-candidate storage, conflicting-value detection, and append-only human review decisions. This layer is intentionally separate from public IRS source ingestion. It does not yet expose an authenticated upload workflow or automatic W-2/1099/K-1 extraction, and it does not promote unreviewed candidates into verified tax facts.

See [Evidence Intelligence](docs/EVIDENCE_INTELLIGENCE.md) for the data flow, review model, and production security gaps.
