# Current Capabilities and Gaps

## Implemented

- Typed source, taxpayer fact, graph node and graph edge domain models.
- Append-only in-memory and SQLAlchemy source registry/review history.
- Official-host bounded PDF retrieval, content-addressed PDF storage and page-level extraction sidecars.
- Append-only SQL extraction-run history with OCR-needed states.
- Fourteen discovered 2025 IRS source candidates: Form 1040, instructions and twelve core supporting schedules.
- 189 extracted Form 1040 (2025) fields covering tax period, special filing indicators, taxpayer/spouse identity and address, filing status, digital assets, four dependent columns, return lines, third-party designee, signatures and paid preparer.
- 73 extracted Schedule 1 (2025) fields covering additional income and adjustments.
- 52 extracted Schedule 1-A (2025) fields covering MAGI, qualified tips, overtime, passenger vehicle loan interest and enhanced senior deductions.
- 62 extracted Schedule 2 (2025) fields covering additional taxes, recaptures, checkboxes and tax totals.
- 35 extracted Schedule 3 (2025) fields covering nonrefundable credits, refundable credits and payments.
- 30 extracted Schedule A (2025) fields covering medical, SALT, mortgage interest, charitable contributions and other itemized deductions.
- 71 extracted Schedule C (2025) fields covering sole-proprietor business metadata, income, expenses, COGS, vehicle and other-expense sections.
- 49 extracted Schedule D (2025) fields covering short-term and long-term capital gains/losses, transaction totals, carryovers and worksheet indicators.
- 147 extracted Schedule E (2025) fields covering rental/royalty properties, partnerships, S corporations, estates, trusts and REMIC records.
- 12 extracted Schedule B (2025) fields covering interest, ordinary dividends, foreign accounts and foreign trusts.
- 33 extracted Schedule 8812 (2025) fields covering child tax credit, other dependent credit and additional child tax credit.
- 25 extracted Schedule SE (2025) fields covering net earnings, Social Security/Medicare tax and the half-SE-tax deduction.
- 84 extracted Schedule F (2025) fields covering farm income, expenses, inventory/accrual method and net farm profit/loss.
- Explicit arithmetic dependencies captured across Form 1040 and the modeled supporting schedules, with source-specific provenance.
- Provenance-bearing candidate cross-form mappings connect Schedule 1, Schedule 1-A, Schedule 2, Schedule 3, Schedule A, Schedule B, Schedule C, Schedule D, Schedule E, Schedule F, Schedule SE and Schedule 8812 to their printed destination fields and source inputs.
- Starter 2025 individual-tax ontology with 21 source-scoped concepts and REPORTED_ON mappings.
- In-memory candidate graph with 13 source nodes, 857 form-field nodes, 21 concept nodes and provenance-bearing extracted edges.
- Tax-year-aware graph traversal; unreviewed edges are excluded by default.
- APIs for source candidates, Form 1040 fields, Schedule 1, Schedule 1-A, Schedule 2, Schedule 3, Schedule A, Schedule B, Schedule C, Schedule D, Schedule E, Schedule F, Schedule SE and Schedule 8812 fields, ontology, graph snapshots and candidate/reviewed traversal.
- React workspace with source library, Form 1040 Explorer, Schedule 1, Schedule 1-A, Schedule 2, Schedule 3, Schedule A, Schedule B, Schedule C, Schedule D, Schedule E, Schedule F, Schedule SE and Schedule 8812 Explorers and graph dependency/ontology lineage views.
- Deterministic Decimal calculation foundation with missing/unverified-input blocking tests.
- Fail-closed graph execution planner: topological dependency ordering, reviewed-edge gating, field-catalog, IRS source-catalog and source-definition approval gates, verified-fact checks, tax-year checks and cycle detection.
- Reviewed graph calculation runtime that executes only year-matched rules with approved source references and exact graph-dependency matching; traces input evidence, operands, output, rule version and authority.
- Source-versioned tax-table lookup primitive with tax-year, filing-status and taxable-income interval matching; one 2025 Single golden row is covered by tests.
- Strict IRS tax-table text parser for complete $0–$100,000 coverage in $50 intervals across four filing-status columns; currently validated with synthetic complete-table fixtures, not yet run against the retrieved production IRS PDF.
- Persisted immutable calculation-rule versions and append-only approval/rejection/revocation events; rule approval requires all cited source records to be reviewed and applicable to the rule tax year, and approved rules become unusable if a cited source is later rejected.
- Persisted graph execution application service that loads approved rules for the planned graph outputs and invokes the deterministic runtime; this is not an authenticated HTTP endpoint.
- Synthetic Alex 2025 integration test from wages, interest, explicit deductions and approved evidence facts through Form 1040 line 24 using persisted, reviewed calculation rules; it does not produce withholding, refund, amount-owed or filing-ready outputs.
- Read-only execution-readiness API at `GET /v1/execution/plan/{node_id}`; it reports blockers and explicitly does not execute calculations.

- PDF taxpayer evidence vault with tenant/taxpayer-partitioned content-addressed storage, SHA-256 integrity checks, page-preserving text extraction and OCR-needed states.
- Taxpayer evidence ingestion service that coordinates private PDF storage with durable evidence/page registration.
- Approved-evidence materialization adapter that produces verified `FactValue` objects only from reviewed, conflict-free, single-source candidate groups, retaining every evidence ID.
- SQLAlchemy persistence for taxpayer evidence metadata, page text, fact candidates and append-only review events.
- Evidence-grounded fact candidates with verbatim page quotations, Decimal source-value validation, tenant/taxpayer/year scoping, conflict detection and approval blocking.
- In-memory evidence workspace and durable repository APIs for listing candidates and recording scoped human review decisions.
- Explicit tenant, taxpayer and role authorization policy primitives; callers must use verified principals rather than request-supplied scope identifiers.
- OIDC RS256 bearer authentication with issuer/audience/JWKS verification, required standard claims, strict TaxGram tenant/taxpayer/role claim validation and fail-closed FastAPI dependency.
- Protected `GET /v1/security/me` endpoint for verifying the authenticated principal and access-grant summary.
- OIDC-protected `POST /v1/taxpayers/{taxpayer_id}/evidence` PDF upload endpoint with tenant scope derived from the verified principal, explicit taxpayer grants, taxpayer/preparer role checks, 20 MiB cap, PDF validation and durable evidence/page persistence. Upload is disabled by default and requires explicit operator configuration.
- Multi-stage Docker build that packages the React UI and FastAPI API on one origin; CI builds the container image.
- Free Render read-only demo blueprint with automatic deployment disabled and no database/persistent disk provisioning. It is not deployed and is not suitable for taxpayer documents or filing workloads.

## Not implemented yet

- Execution of the batch retrieval/extraction command against all fourteen IRS sources and human approval of the resulting artifacts.
- OCR for scanned pages and semantic extraction of remaining schedules, instructions, tax rules and source locators.
- Human review and approval of the extracted form catalogs, ontology and graph assertions.
- OCR for scanned taxpayer documents and W-2/1099/K-1/broker/property document extraction adapters.
- Full ontology with statutory definitions, eligibility rules, thresholds, exceptions and reviewed temporal applicability.
- Persisted graph repository and interactive spatial graph canvas.
- Evidence candidate listing/review APIs and reviewer UI protected by OIDC and resource-derived tenant/taxpayer authorization; only the upload route currently has API-level protection.
- Reviewed tax calculation specifications for real tax rules and complete graph-driven execution of schedules and Form 1040. The generic runtime and one-row tax-table lookup are foundations; no complete tax return rule set is approved or activated.
- Authenticated rule-review API/UI and reviewer identity integration. The current rule repository is a backend persistence/governance foundation and is not an authentication boundary.
- Reviewed aggregation-rule registry for combining multiple payer/account/property source keys; the materializer blocks these cases until such rules exist.
- Persistent approved-fact ledger and complete evidence-concept-to-IRS-ontology mapping.
- Production-grade identity-provider configuration and authorization across every evidence, fact-review, calculation and return route; database row-level tenant isolation; encrypted durable database/object storage; key management; malware scanning/quarantine; rate limiting; retention/deletion controls; access audit; backup/restore tests; independent security review and production deployment.

## Trust statement

The source candidates are discovered, not retrieved or approved. The graph and ontology are extracted candidate snapshots, not approved tax knowledge. All current graph edges and concepts are unreviewed and excluded from default execution traversal. The graph execution planner reports approval blockers; it does not execute calculations or promote candidate edges. Taxpayer evidence candidates remain unverified until explicitly reviewed. The OIDC upload API is disabled unless configured, and the underlying evidence repository remains an application persistence layer rather than an authentication boundary. The free Render blueprint is a read-only demo only. No full return calculation or filing-ready output is claimed.
