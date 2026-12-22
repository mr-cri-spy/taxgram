# TaxGram V2 research staging

This is an isolated research implementation. It preserves the existing application and has no production deployment or filing capability.

## Run locally

From the repository root, install `python -m pip install -r v2/requirements.txt`. Then run

    cd v2
    python -m pytest -q --disable-warnings
    python benchmark.py
    uvicorn api:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000. The explorer uses only the shared candidate ontology. The query workspace runs named, fixed SPARQL 1.1 SELECT queries. D3 is bundled under its license.

## Offline case

The adapter requires the existing tools/mfj1_review parser and its pypdf dependency. Install that tool's requirements separately. Keep the original archive and all outputs in restricted local storage. The adapter extracts only 2025-FromAccount PDFs before execution. It requires explicit confirmation of distinct current records and ownership. This flag is a reviewer assertion and does not establish eligibility.

    python mfj_adapter.py /private/case.zip --confirm-distinct
    python validate_case.py /private/case.zip --confirm-distinct

The latter opens 2025-ToAccount only after executing the supported source path. It compares the capital gain field only. The total-income path stops when the allowed rental amount is unknown. The raw trace contains financial information and must remain private. These commands are local research tools.

## Architecture

The shared RDF named graph contains year-specific candidate rules, dependencies, effective intervals and citations. Explicit relationship resources carry edge metadata. TriG serialization persists the graph. SHACL validates basic rule shape and date ordering. Customer facts can be placed in a separate named graph within the same dataset. The library helper requires an authorized caller and provides no tenant authorization by itself. The HTTP app exposes shared knowledge only.

Execution discovers dependencies from RDF, detects cycles and missing facts and evaluates supported sums in integer cents. The current rules assume the restricted case path and require human review. The source inventory includes retrieval timestamps and SHA-256 hashes of official IRS PDFs. Retrieval does not approve a rule.

## Coverage and limitations

The supported candidate path covers selected covered Form 8949 sales, Schedule D, partnership income aggregation and several Schedule E to Schedule 1 mappings. The adapter supports the specific two-W-2, two-K-1 sample shape. The independent capital gain comparison passed for the local case with distinct-record confirmation. Rental eligibility remains unresolved. Total income, deductions, credits, tax, complete schedules and return generation remain incomplete.

Rules are candidates and lack independent tax-professional approval. RDF set semantics cannot represent repeated operands without separate edge resources. Only additive rules are implemented. Full applicability, rounding, tax worksheets, passive activity, basis and at-risk rules require further implementation. No filing or e-file compliance is claimed.

## Security and deployment

The local HTTP service accepts no customer uploads or arbitrary SPARQL. It has no authentication and must remain bound to localhost. A production service needs tenant authorization, isolated storage, resource limits, audit controls, encryption, retention and security review. Named graphs alone are not an authorization boundary. The Dockerfile is for synthetic staging only. Rollback by stopping the separate container. Existing services remain unchanged.

## Storage evaluation

RDFLib with TriG provides lightweight local persistence and SPARQL for the prototype. It has no transactional server or multi-tenant security boundary. Apache Jena TDB2 with Fuseki is an Apache-licensed transactional RDF server candidate. RDF4J offers a Java repository API and SPARQL server with configurable stores. Oxigraph offers an embedded Rust-backed RDF store and SPARQL endpoint. GraphDB offers a managed semantic database product with edition-dependent licensing and reasoning features. Evaluate current licensing and operational terms before selecting a server. No comparative benchmark has been run for those servers.

References include https://jena.apache.org/documentation/tdb2/ and https://jena.apache.org/documentation/fuseki2/ and https://rdf4j.org/documentation/ and https://oxigraph.org/ and https://www.ontotext.com/products/graphdb/

## Review walkthrough

1. Open the local explorer and inspect the shared graph and a rule citation.
2. Run the named MFJ and dependency queries.
3. Select Form 1040 line 7a and follow its Schedule D and 8949 dependencies.
4. Run the offline case adapter after confirming the source set.
5. Run the separate validation command and inspect the match and total-income hold.
6. Resolve rental eligibility, tax computations and remaining form coverage with a qualified reviewer before any release.

Benchmark results in benchmark.json are single local runs with Python allocation tracing enabled. They include no concurrent server load or browser rendering measurements. They do not establish enterprise capacity.

## Reviewer-assisted private draft

The restricted 2025 MFJ draft can compute a candidate Form 1040 using source-only
facts, graph-derived income paths and the IRS tax table or qualified-dividends
worksheet. It requires separately documented reviewer decisions for deductions,
rental eligibility, credits and additional taxes. It does not independently
determine those decisions or generate complete filing forms.

Copy `review-template.json` into restricted local storage. A qualified reviewer
must establish scope, document each decision and verify the rental loss ceiling.
Leave unknown values blank. Zero means the reviewer has established zero.
The worksheet eligibility assertion excludes special gain and other methods.

    python generate_draft.py /private/case.zip /private/review.json /private/draft.json --confirm-distinct

The output must be a new file. It is created with owner-only permissions and
contains private financial data. Keep expected returns separate until after
execution. Do not publish the draft or use it for filing. The review assertions
are not independently verified by this software.

The tax table is transcribed from the official 2025 Form 1040 instructions at
https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf . The worksheet covers only
ordinary income, qualified dividends and eligible net capital gain. The tax
computation and all reviewer decisions require independent validation.
