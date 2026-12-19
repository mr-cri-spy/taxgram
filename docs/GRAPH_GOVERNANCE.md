# Graph Governance — Form 1040 Candidate Snapshot

## Current graph contents

The first TaxGram graph snapshot is generated from the extracted Form 1040 (2025) field catalog:

- One IRS source node for Form 1040 (2025).
- 87 FormField nodes.
- 21 TaxConcept nodes scoped to tax year 2025, with source-derived descriptions and REPORTED_ON mappings.
- One `DEFINES_FIELD` edge per field from the source node.
- `CALCULATED_FROM` edges only for arithmetic explicitly printed on the form.

External schedule/form references remain metadata on the field node. They are not expanded into graph nodes until the relevant official documents are ingested and modeled.

## Review status and traversal policy

All current graph edges and ontology concepts are `extracted`, not `reviewed`. They are available in the graph snapshot for inspection, but the default upstream traversal excludes them. Candidate exploration requires the explicit `include_unreviewed=true` query parameter.

This prevents extracted relationships from silently becoming executable dependencies. A future approval workflow must promote reviewed graph assertions through a governed, versioned process before calculation execution can consume them.

## API

- `GET /v1/graph` — candidate graph snapshot including node attributes and edge verification status.
- `GET /v1/graph/{node_id}/upstream?tax_year=2025` — reviewed edges only.
- `GET /v1/graph/{node_id}/upstream?tax_year=2025&include_unreviewed=true` — explicit candidate exploration.
- `GET /v1/ontology/2025` — extracted concept definitions and field mappings.

## Limitations

The graph is currently built in memory from the form catalog. It is not yet persisted, multi-tenant, editable through a graph studio or backed by a reviewed ontology. The graph explorer displays dependency lineage rows; an interactive spatial graph canvas remains future work.
