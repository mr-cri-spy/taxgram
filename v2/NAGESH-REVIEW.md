# Interactive review of the MFJ1 research graph

## Scope and counts

The explorer represents a bounded 2025 Married Filing Jointly research model.
It does not represent all IRS knowledge or every field in every output form.
The current shared projection contains 245 nodes and 330 relationships.
The nodes comprise 88 calculation outputs, 88 candidate rules, 20 citation
nodes and 49 input concepts. Some calculations and inputs are intermediate
concepts rather than printed form lines. The Overview's Form line nodes count
uses the displayed form-line identifiers in this projection, not an IRS-wide
inventory. Citation nodes can refer to different pages of one publication.

## Walkthrough

1. Open Knowledge graph to inspect shared rules before case facts are added.
2. Open Case workspace to see synthetic evidence. Select a source fact or
   input, expand Explore a path, choose Forward impact and trace from selected.
   Highlighted connections and the field list show reachable outputs.
3. Select an output and choose Backward dependencies. Select any highlighted
   node to inspect a path from the starting point.
4. Select a calculated field and choose Check output trace. Inspect ordered
   operands, candidate rule versions, citations and contributing synthetic
   evidence. Missing inputs hold the calculation.
5. Open a related preparer decision from the path panel, or use Preparer
   decisions to see all curated prompts. Review the evidence request and the
   implications of each option. Session notes do not approve a rule or change
   a calculation.

## What the check proves

The trace check compares the execution against the graph's dependency closure,
operand order, rule and source identity. Arithmetic is checked with a
separate implementation, including the restricted tax worksheet. Both
implementations use the same IRS tax table data. This establishes limited trace consistency, not legal
correctness. Candidate rules and synthetic evidence remain unapproved.

The separate offline reference comparator checks mapped Form 1040 numeric
fields after a draft is frozen. It does not validate every schedule, identity
field or filing requirement. A complete independent MFJ1 comparison and
professional review remain open. Private documents and reference values must
stay in restricted storage.

## Review prompts

Prompts are curated links to graph concepts for rental loss limitations,
deduction choice, QBI and the income tax method. Missing model inputs are
flagged. The options describe possible review actions and conditional
implications. A qualified preparer must establish eligibility and document the
decision. The public preview does not authenticate or approve decisions.
