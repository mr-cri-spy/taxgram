# Approved Evidence Fact Materialization

## Purpose

This adapter is the controlled boundary between taxpayer evidence review and the existing `FactValue` model used by TaxGram's deterministic calculation engine.

It is intentionally conservative. An approved candidate does not automatically become a tax fact if other candidate records could make the value incomplete or ambiguous.

## Materialization requirements

A candidate can materialize only when:

1. The candidate belongs to the requested tenant, taxpayer, and tax year.
2. It has an explicit human approval event.
3. Every non-rejected candidate for the same concept and unit in that taxpayer/year scope has been reviewed.
4. No unresolved conflicting values exist for the candidate's source key.
5. All remaining approved candidates for that fact key agree on the same Decimal value.
6. All candidates share one source key, or the adapter blocks and waits for a separately reviewed aggregation rule.

When several approved evidence records support the same source key and agree on the same value, the adapter combines their evidence IDs into one `FactValue`. It does not sum values across distinct source keys. This prevents a multi-employer W-2 case from being silently treated as a single-source amount or from producing a partial wage total.

## Result statuses

- `materialized` — a verified `FactValue` was created in memory with all supporting evidence IDs.
- `blocked_unapproved` / `blocked_rejected` — the selected candidate lacks an approval decision or was rejected.
- `blocked_review` — another candidate in the same fact scope is still pending review.
- `blocked_conflict` — multiple values remain for the same source key.
- `blocked_multiple_source_keys` — more than one payer/account/property component exists and no reviewed aggregation specification is available.
- `not_found` — the candidate is not visible in the requested taxpayer scope.

## Current limitations

- Materialized `FactValue` objects are runtime outputs, not yet persisted as a separate approved-fact ledger.
- There is no automatic mapping from every extracted document label to an IRS ontology concept.
- Multi-source aggregation (for example, wages from multiple employers) requires a reviewed rule specification and is intentionally blocked here.
- Authentication and authorization remain responsibilities of the calling application; this adapter accepts explicit scope identifiers but does not authenticate users.
