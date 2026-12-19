# Graph Governance — 2025 Form 1040, Schedule 1 and Schedule 2 Candidate Snapshot

## Current graph contents

The current candidate graph is generated from the extracted 2025 Form 1040, Schedule 1 and Schedule 2 field catalogs:

- Three IRS source nodes: Form 1040, Schedule 1 and Schedule 2.
- 189 FormField nodes for Form 1040.
- 71 FormField nodes for Schedule 1.
- 60 FormField nodes for Schedule 2.
- 21 TaxConcept nodes scoped to tax year 2025, with source-derived descriptions and REPORTED_ON mappings.
- One DEFINES_FIELD edge per form field from its corresponding source node.
- CALCULATED_FROM edges only for arithmetic explicitly printed on each form.
- Four cross-form POPULATES_FIELD candidates:
  - Schedule 1 line 10 → Form 1040 line 8.
  - Schedule 1 line 26 → Form 1040 line 10.
  - Schedule 2 line 3 → Form 1040 line 17.
  - Schedule 2 line 21 → Form 1040 line 23.

The schedules explicitly direct these totals to the Form 1040 lines. All edges remain extracted candidates and have not been human-approved.

## Review status and traversal policy

All current graph edges and ontology concepts are extracted, not reviewed. They are available for inspection, but default upstream traversal excludes unreviewed edges. Candidate exploration requires the explicit include_unreviewed=true query parameter.

## API

- GET /v1/graph — candidate graph snapshot including node attributes and edge verification status.
- GET /v1/graph/{node_id}/upstream?tax_year=2025 — reviewed edges only.
- GET /v1/graph/{node_id}/upstream?tax_year=2025&include_unreviewed=true — explicit candidate exploration.
- GET /v1/ontology/2025 — extracted concept definitions and field mappings.
- GET /v1/forms/1040/2025/fields — Form 1040 field inventory.
- GET /v1/forms/schedule-1/2025/fields — Schedule 1 field inventory.
- GET /v1/forms/schedule-2/2025/fields — Schedule 2 field inventory.

## Limitations

The graph is currently built in memory from three form catalogs. It is not yet persisted, multi-tenant, editable through a graph studio or backed by a reviewed ontology. The graph explorer displays dependency lineage rows; an interactive spatial graph canvas remains future work.
