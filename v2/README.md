# TaxGram V2 research workspace

An isolated 2025 married-filing-jointly research implementation. The existing
application remains unchanged. This is a candidate calculation system and does
not create an IRS filing-ready return.

## Run the explorer

From the repository root:

    python -m pip install -r v2/requirements.txt
    cd v2
    python -m pytest -q --disable-warnings
    python benchmark.py
    uvicorn api:app --host 127.0.0.1 --port 8000

The GitHub workflow also runs a Playwright browser smoke test. To run it locally,
install Playwright and Chromium, then run `python browser_smoke.py`.

Open http://127.0.0.1:8000 . The four views show the shared ontology, synthetic
case, calculation path and execution trace. Select a field for its rule and
source. Use Dependencies or Impact to explore multiple hops. The SPARQL workspace
runs fixed read-only queries. All web data is synthetic.

## Graph architecture

`knowledge.trig` is the persisted shared RDF graph. The runtime reads it before
any customer facts. Rebuild after editing rules or sources with
`python v2/engine.py` from the repository root. The tests check that the
persisted graph matches its builder.

Rules have effective intervals, year, filing status, candidate status, source
and ordered operand edges. The end date is exclusive. The engine traverses
those edges, detects missing inputs and cycles, and uses deterministic
operations in integer cents and whole-dollar form rounding. Source hashes and
retrieval dates are in `sources.json`. Rules remain subject to review.

The candidate path includes covered 8949 sales, Schedule D, restricted Schedule
E and Schedule 1, Schedule SE, Forms 8959, 8960 and 8995, a limited Schedule A
comparison, and Form 1040 totals and tax worksheet. The supported QBI path
excludes 8995-A, carryovers, REIT/PTP and cooperative adjustments. The
rental path excludes prior suspended losses, special allowances, multiple loss
activities and excess business loss complications. The tax worksheet excludes
special capital gain methods.

## Private review

Install the existing MFJ parser requirements from `runner/requirements.txt`
in a checkout containing `runner`, or from `tools/mfj1_review/requirements.txt`
in the GitHub repository. Keep all source files, review decisions and outputs
in restricted local storage.

Create a source-bound private template first, from `v2`:

    python review_manifest.py /private/case.zip /private/review.json
    python preflight.py /private/case.zip --review /private/review.json

Use `--basic` with the first command only for the older basic draft path.
The template contains source hashes and unconfirmed decisions. A qualified reviewer
must verify the scope flags, source ownership, category eligibility and evidence
for each amount. Zero means verified zero. The rental basis and at-risk
capacities must be available to the specific activity after applicable prior
limitations. Passive income is the eligible amount available to offset that
loss. QBI classification and the allocable part of the SE deduction require
review. Schedule A category amounts must already satisfy their individual
eligibility and limits. The MAGI paths assume no foreign-income adjustments.
Other taxes and payments must exclude amounts calculated by the graph.
The payment lines require separate reviewed amounts, including any additional
Medicare withholding in other withholding.
The draft commands require the reviewed manifest to match the exact source set.
If documents change, create a new template and review the decisions again.
Keep templates and manifests in restricted storage. The reviewer name and
assertions are not authenticated or independently verified by software.

    python generate_extended.py /private/case.zip /private/review.json /private/draft.json --confirm-distinct
    python render_draft.py /private/draft.json /private/draft.html

Run these from `v2`. Outputs are created with owner-only permissions and never
overwrite existing files. The JSON contains private financial data and source
hashes. The HTML is a review report, not an official form. The blank template
intentionally holds execution. The older `generate_draft.py` remains available
for a simpler reviewer-assisted scenario.

## Independent comparisons

    python validate_case.py /private/case.zip --confirm-distinct
    python validate_payroll.py /private/case.zip --confirm-distinct --confirm-payroll

These commands freeze candidates before reading reference documents. The
comparison flags are assertions of source review. No expected return is
passed to the engine. Full-return comparison remains outstanding.

## Deployment and security

The Dockerfile is for an isolated synthetic research service. From the
repository root, build with `docker build -f v2/Dockerfile -t taxgram-v2 .`.
Bind the container port to localhost. The HTTP service has no authentication
and must not accept private data or be exposed publicly. A production deployment
requires tenant authorization, transactional storage, encrypted data, audit
controls, query limits and security review. The named-graph helper alone does
not provide isolation.

RDFLib and TriG provide portable local persistence. Jena TDB2/Fuseki, RDF4J,
Oxigraph and GraphDB remain server options for evaluation. The included
benchmark measures a single local process with allocation tracing and does not
establish concurrent or enterprise performance. No production deployment or
filing compliance is claimed.

## Check readiness

    python preflight.py /private/case.zip --review /private/review.json

Add `--confirm-distinct` only after confirming the source records. The
preflight reports missing assertions and documented amounts without exposing
financial values. Passing it does not verify eligibility.

## Compare a frozen draft

After generating a private draft, compare it separately with the reference
return. The comparator checks source hashes and never calls the tax engine.

    python validate_draft.py /private/draft.json /private/case.zip --private-report /private/comparison.json

The console shows field statuses only. Blank reference fields remain unpaired.
The private report contains financial amounts. A match does not establish
eligibility or filing readiness.

## Source-only evidence reconciliation

    python evidence_review.py /private/case.zip /private/source-review.json

This produces provisional calculations, conditional income bounds and a list
of unresolved decisions with source document numbers. It never reads reference
returns. Structural identity checks permit provisional arithmetic only. The
report contains private amounts and must remain in restricted storage. It
cannot establish basis, participation, HSA eligibility or credit entitlement.

## Private decision packet and independent arithmetic checks

From `v2`, create a source-only packet in a restricted directory.

    python review_packet.py /private/case.zip /private/decisions.json

The packet links review questions to source documents and includes provisional
receipt totals. EOB responsibility is excluded from the receipt total. Gift
amounts are kept separate until overlap and eligibility are resolved. The
packet contains private amounts and document hashes. Do not upload it to the
public preview. All decisions remain unapproved. Complete the existing
source-bound review template only after a qualified reviewer verifies the
underlying evidence.

Trace checks now use a separate arithmetic implementation for supported
operations, including the restricted MFJ tax worksheet. Both implementations
share the IRS tax table data. These checks establish arithmetic consistency
within the modeled rules. They do not establish legal correctness, evidence
completeness or professional approval. Unknown operations fail the check.

## Publish PDF and decision history

The synthetic workspace exports a PDF containing populated 2025 IRS form
layouts and the recorded decision history. Each decision includes its selected
option, alternatives, rationale, server timestamp, identity type and a link to
its graph location. The forms are research copies with identity and unsupported
fields left blank. They cannot be filed. Decisions are advisory and do not
change the calculation.

The server stores append-only decision events in SQLite. Demo sessions have
server-generated identities scoped to their own browser cookie. They do not
identify a verified person. To enable named research reviewers, configure
`TAXGRAM_REVIEWERS` as a JSON object mapping long random secret tokens to
reviewer names. Reviewers share the research workspace. Use HTTPS, keep tokens
secret and set `TAXGRAM_DEMO_SESSIONS=false` to require tokens. This is a
research authentication mechanism and needs enterprise identity, authorization
and security review before handling real taxpayer data.

Set `TAXGRAM_REVIEW_DB` to a path on a persistent mounted disk for durability
across deployments. The default /tmp database is ephemeral on Render. Configure
backups and access controls for the disk. Demo sessions expire after seven
days. A lost demo cookie cannot recover its private workspace. Set
`TAXGRAM_PUBLIC_URL` to the HTTPS service origin for stable PDF graph links.
Only the fixed synthetic case is available through the preview API.
