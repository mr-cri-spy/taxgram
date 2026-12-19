# Graph Governance — 2025 Form 1040 and Schedule 1 Candidate Snapshot

## Current graph contents

The current candidate graph is generated from the extracted 2025 Form 1040 and Schedule 1 field catalogs:

- Two IRS source nodes: Form 1040 and Schedule 1.
- 189 FormField nodes for Form 1040.
- 71 FormField nodes for Schedule 1.
- 21 TaxConcept nodes scoped to tax year 2025, with source-derived descriptions and REPORTED_ON mappings.
- One DEFINES_FIELD edge per form field from its corresponding source node.
- CALCULATED_FROM edges only for arithmetic explicitly printed on each form.
- Two cross-form POPULATES_FIELD candidates: Schedule 1 line 10 to Form 1040 line 8, and Schedule 1 line 26 to Form 1040 line 10.

Schedule 1 lines 10 and 26 explicitly direct their amounts to the corresponding Form 1040 lines. The edges are still extracted candidates and have not been human-approved.

## Review status and traversal policy

All current graph edges and ontology concepts are extracted, not reviewed. They are available for inspection, but default upstream traversal excludes unreviewed edges. Candidate exploration requires the explicit include_unreviewed=true query parameter.

This prevents extracted relationships from silently becoming executable dependencies. A future approval workflow must promote reviewed graph assertions through a governed, versioned process before calculation execution can consume them.

## API

- GET /v1/graph — candidate graph snapshot including node attributes and edge verification status.
- GET /v1/graph/{node_id}/upstream?tax_year=2025 — reviewed edges only.
- GET /v1/graph/{node_id}/upstream?tax_year=2025&include_unreviewed=true — explicit candidate exploration.
- GET /v1/ontology/2025 — extracted concept definitions and field mappings.
- GET /v1/forms/1040/2025/fields — Form 1040 field inventory.
- GET /v1/forms/schedule-1/2025/fields — Schedule 1 field inventory.

## Limitations

The graph is currently built in memory from the two form catalogs. It is not yet persisted, multi-tenant, editable through a graph studio or backed by a reviewed ontology. The graph explorer displays dependency lineage rows; an interactive spatial graph canvas remains future work.
