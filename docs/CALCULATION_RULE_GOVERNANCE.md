# Calculation Rule Governance

## Purpose

TaxGram calculations must be reproducible and legally traceable. A calculation rule is a versioned, reviewable artifact; it is not executable merely because an LLM proposed it or because its code passes tests.

## Rule record

Each immutable rule version stores:
- Stable rule ID and version.
- Output graph node and tax year.
- Deterministic CalculationSpec, including operation, ordered input concepts, output concept, rounding policy and optional tax-table rows.
- IRS source IDs and HTTPS authority references.
- Optional valid-from and valid-to dates.
- Registration timestamp.

A changed formula, dependency, authority, tax-year scope or table row requires a new rule version. Existing versions are never overwritten.

## Approval lifecycle

pending → approved | rejected

approved → revoked

Rejected and revoked versions are terminal. A replacement must use a new version.

Every review event is append-only and records:
- Event ID.
- Rule ID and version.
- Decision.
- Reviewer.
- Rationale.
- Timezone-aware timestamp.

## Approval gates

A reviewer cannot approve a rule unless every cited source:
1. Exists in the TaxGram source registry.
2. Covers the rule's tax year.
3. Has a current source-review status of reviewed.

For tax-table rules, every row's source ID must also be included in the rule's cited source IDs.

The runtime independently verifies that rule sources are present on the graph output node or its reviewed dependency edges. The graph plan must be ready; its dependencies must match the rule inputs exactly; all facts must be verified and year-matched.

## Runtime revocation behavior

Rule approval does not permanently override source governance. If a cited source is later rejected, the repository will no longer return the rule as executable. A rule can also be explicitly revoked through a new append-only review event.

## What this does not do

- It does not automatically approve IRS sources, graph edges, facts or rules.
- It does not infer a tax rule from an extracted form label.
- It does not provide a tax-professional sign-off.
- It does not mean that a complete Form 1040 calculation has been implemented.

The repository currently has a generic deterministic runtime and a one-row 2025 tax-table golden fixture. Real tax rules must still be entered, source-reviewed, independently tested and approved before they can drive a return.
