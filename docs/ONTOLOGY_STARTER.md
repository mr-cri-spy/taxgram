# US Individual Tax Ontology — 2025 Starter

## Scope

The first ontology slice contains 21 concepts surfaced directly by the 2025 Form 1040 line inventory: wages, taxable interest, ordinary dividends, taxable IRA/pension/social-security amounts, capital gain or loss, additional income, total income, adjustments, adjusted gross income, total deductions, taxable income, tax, total tax, withholding, estimated payments, refundable credits, total payments, overpayment and amount owed.

Each concept includes a canonical identifier, display name, source-derived description, aliases, category, tax-year applicability, source form-field identifier and provenance. Descriptions intentionally state the corresponding Form 1040 line label; they do not claim to be complete statutory definitions.

## Relationships

Each starter concept has a `REPORTED_ON` relationship to its corresponding Form 1040 field. The existing field graph separately records arithmetic printed directly on the form.

## Status

All concepts and relationships are `extracted`, not `reviewed`. This ontology does not yet encode eligibility rules, statutory definitions, thresholds, exceptions, filing-status logic or schedule calculations. Those require authoritative source ingestion and human review before approval.

## Implementation

- Python: `src/taxgram/ontology.py`
- API: `GET /v1/ontology/2025`
- Graph seed: `src/taxgram/graph_seed.py`
- Validation: canonical ID uniqueness, source-field existence, source provenance, tax-year scope and relationship endpoint validation.
