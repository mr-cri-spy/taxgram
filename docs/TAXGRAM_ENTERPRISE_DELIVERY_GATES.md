# TaxGram product direction: proof before platform

## Acceptance order

1. **Gate A: two-year single filer exercise.** Correct, source-backed 1040
   outputs, year-aware lineage, fail-closed missing inputs; independent tax
   table checks and a reviewer walkthrough. No unrelated platform expansion.
2. **Gate B: supplied married-filing-jointly sample.** In a private environment,
   inventory and hash supplied From-Account inputs and To-Account expected
   outputs. Create an independently reviewed field mapping and rule inventory.
   Run end-to-end and reconcile line by line, preserving discrepancies.
3. **Gate C: supervised preparer pilot.** Real extraction, conflict review,
   source/rule approval, calculation and exception workflow, audit and export.
   Require a qualified tax reviewer, authorization and test corpus.
4. **Gate D: enterprise commercialization.** Tenant isolation, security and
   retention controls, observability, recovery tests, compliance review and
   approved operational integrations. Never represent a demo as filing ready.

## DragData capabilities to selectively carry forward

The original architecture supports multi-file ingestion and profiling,
entity/relationship discovery, reversible duplicate handling and conflict
review, graph traversal, search, lineage and temporal history, incremental
updates, semantic exports (RDF/OWL/SHACL and OKF), and read-only or
propose-only agent tools. These are reusable ideas and implementation
candidates, not a claim that they are all already present in TaxGram.

| Capability | TaxGram design | Gate |
|---|---|---|
| Multi-document ingestion | Private immutable documents with page/field evidence | B/C |
| Schema and relationship discovery | Propose mappings into typed tax concepts | B/C |
| Entity resolution | Payer, taxpayer, property and account scoped deduplication | C |
| Temporal ontology | Semantic identifier with year-specific form fields and rule validity | A/C |
| Lineage | Fact -> rule and parameters -> calculated field -> output form | A/B |
| Conflicts | Retain competing values; reviewer decision before calculation | B/C |
| Graph exploration | Output-first field traversal with evidence and rule inspector | A/C |
| Incremental changes | Revisioned facts and replay, with diff and impact analysis | C |
| Semantic export | Versioned RDF/OWL/SHACL and graph JSON, no taxpayer data by default | D |
| Agent tools | Read verified graph; propose facts; never approve or invent arithmetic | C/D |
| Access and operations | Role gates, tenant boundaries, monitoring, backup/restore | C/D |

## Integration strategy

Existing GitHub, Render, Gmail, Figma and Confluence connections cover code,
review, demo hosting, correspondence, design and documentation. No additional
plugin is required for Gate A. For Gate B, the private sample dataset is
required; use a user-authorized private document transfer, never public Git
or a public demo. Use a single managed Postgres provider for the pilot, not
multiple competing databases. Object storage, monitoring and paid services
are selected only after scope, budget, privacy and retention are agreed.

Platform changes are subordinate to correctness gates. Do not activate
unreviewed rules, fabricate review decisions, or publish source documents,
client data or private correspondence to a public repository.
