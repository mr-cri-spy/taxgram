# Persisted Graph Execution

## Purpose

`PersistedGraphExecutionService` is the application-service bridge between the governed
calculation-rule registry and the deterministic graph runtime. A caller supplies a graph,
a target node, a tax year and already-reviewed facts. The service derives the calculation
outputs required by the planner, loads only approved rules for those outputs and delegates
the calculation to `ReviewedGraphCalculationRuntime`.

## Execution sequence

1. Build a fail-closed graph execution plan for the requested target and tax year.
2. If planning is blocked or cyclic, return the runtime's blockers without loading rules.
3. Identify planned output nodes with reviewed `CALCULATED_FROM` edges.
4. Load the unique approved, tax-year-matched rule for each output from the SQLAlchemy registry.
5. The registry rechecks every cited IRS source's current review status before returning a rule.
6. The runtime verifies exact graph dependencies, rule year, provenance, fact status and units.
7. Return deterministic output and an evidence/rule/source trace, or explicit blockers.

## Safety boundary

- Missing rules, facts and source approvals remain blockers; they are never treated as zero.
- Ambiguous multiple approved versions for one output node raise an error and must be reconciled.
- This service does not approve sources or rules, infer tax treatment, or render a filing return.
- It is not an HTTP endpoint and does not authenticate or authorize callers.
- A future API must enforce tenant/taxpayer access before facts reach this service and must
  use tenant-scoped graph, fact and rule repositories. Do not expose it as a public endpoint
  until that authorization and persistence boundary exists.

## Validation

The integration tests use a synthetic, explicitly reviewed graph and an approved fixture rule.
They prove that a persisted rule can be loaded and executed with evidence lineage, and that
execution blocks when no approved rule exists. They do not certify a real IRS tax rule.
