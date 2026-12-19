# Reuse and Migration Plan

## Preserve

1. Tax-specific ontology concepts and temporal semantics.
2. IRS source registry and source verification metadata.
3. Calculation catalogue, tax-table extraction assets and regression tests for supported years.
4. Form 1040 and schedule mappings with source citations.
5. Evidence extraction patterns that do not leak taxpayer data.
6. Graph traversal and lineage semantics.

## Refactor before porting

- Move from the `dragdata` namespace to stable TaxGram domain modules.
- Separate source authority, ontology, evidence, rules, calculations, execution and audit services.
- Replace generic DataGram navigation and terminology with tax-specific workflows.
- Add tenant and taxpayer boundaries before accepting real taxpayer data.
- Add append-only source/rule/evidence versioning and governed approval APIs.

## Do not port as core

Generic enterprise domain packs, unrelated connectors, broad data catalog features and unvalidated Foundry deployment claims. Foundry can remain an optional integration after the tax workflows are independently useful.

## Migration order

1. Source registry and tax-year model.
2. Tax ontology and graph contracts.
3. Form 1040 2025 fields and schedule mappings.
4. Evidence facts and review workflow.
5. Deterministic calculation catalogue with regression fixtures.
6. Graph-driven execution and lineage.
7. React graph / form / evidence workspaces.
8. Identity, tenant isolation, audit, retention and deployment acceptance.
