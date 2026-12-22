# Graph explorer

Run the V2 research service from `v2` with `uvicorn api:app --host 127.0.0.1 --port 8000`. Open the local address in a browser. The Dockerfile in this directory is intended to be built from the repository root.

- **Full graph** shows the complete projected 2025 MFJ research knowledge graph. Pan, zoom, select a node, search and filter node or relationship types.
- **Live tree** starts at the selected node or focus field. Use the plus/minus on a row to expand or collapse it. Change depth or direction to explore dependencies and downstream impact. Open a node as the new root to continue beyond the visible limit. Previous root returns to the prior root.
- **Synthetic case** adds example evidence and computed values. **Calculation** limits the selected field trace to its calculation dependencies. **Execution trace** also includes rules, sources and synthetic evidence.
- The inspector lists connected nodes and rule metadata. Select a source to open its citation. Citation references may be candidates and require independent review.
- The SPARQL workspace runs predefined read-only queries. There is no public endpoint for arbitrary queries or private taxpayer data in this research service.

Edges in the full graph point from a field to its dependencies and rule, and from a rule to its sources. Tree direction follows or reverses these edges. A repeated node can appear on several branches of a tree. A return arrow marks a cycle. Tree rendering stops at 350 entries per view; select a node as root to continue.

The projection reads the persisted RDF knowledge graph. Synthetic evidence and calculated values are explicitly labeled. This explorer does not establish full MFJ1 correctness or filing readiness.

## User and administrator views

The User view shows plain-language names, form references, calculation inputs,
source links and downstream impact. Select a label or node, then use
Dependencies or Impact to open its live tree. Zoom in to reveal additional labels.

The Administrator view adds read-only rule versions, validity dates, review
states, graph identifiers, a candidate-rule summary and fixed SPARQL queries.
The view switch changes presentation only. It does not grant permissions or
approve rules. This public preview contains synthetic evidence only.

## Unified workspace

The preview uses one application shell with Overview, Knowledge graph, Live
tree, Forms & schedules, Case workspace, Calculation trace, IRS source library,
Activity history and Administration. Links between these sections preserve the
selected field where applicable and use browser history. Source details and
linked rules are available inside the library. Opening the original IRS
publication is optional.

Activity history stores up to 100 recent navigation and inspection entries in
the current browser's local storage. It is not an authenticated audit log or
shared account history. The administrator section remains read-only.
