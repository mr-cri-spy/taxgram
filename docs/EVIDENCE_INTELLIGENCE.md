# TaxGram Evidence Intelligence

## Purpose

The evidence layer is the taxpayer-data counterpart to the public IRS source registry. It stores taxpayer-provided documents separately, preserves page-level text, records candidate facts with verbatim source quotations, detects competing values, and requires an explicit human decision before a candidate can be approved.

It does not decide tax treatment, infer a filing position, or calculate a return.

## Current implementation

- PDF-only taxpayer evidence vault with configurable byte and page limits.
- Content-addressed file storage partitioned by tenant and taxpayer; filenames are metadata only and never used as filesystem paths.
- SHA-256 integrity checks, restrictive directory/file permissions, and scope checks on document reads.
- Page-number-preserving text extraction; pages with no searchable text are marked as needing OCR.
- Evidence documents, extracted page text, fact candidates, and review events persisted in SQLAlchemy tables.
- Fact candidates require a tenant, taxpayer, tax year, concept, exact source quotation, page locator, source-rendered amount, normalized Decimal value, extractor identity, and optional confidence.
- The repository checks that the cited quotation exists verbatim on the specified page and that the normalized Decimal equals the cited source value.
- Conflicting values for the same taxpayer, tax year, concept, unit, and source key are surfaced as a conflict group. Conflicts block approval until one candidate is rejected or otherwise reconciled.
- Review decisions are append-only events. Approved and rejected candidates cannot be silently overwritten.
- Candidate listing and review operations require explicit tenant and taxpayer scope.

## Data flow

1. A trusted application layer receives a taxpayer PDF and an authenticated tenant/taxpayer scope.
2. `FilesystemEvidenceVault.store_pdf` validates the PDF, enforces size/page limits, computes its digest, stores it in the private vault, and returns extracted page text and evidence metadata.
3. `SQLAlchemyEvidenceRepository.register_document` persists immutable document metadata and page text.
4. An extraction adapter (future model-assisted or deterministic document parser) proposes a `FactCandidate`. The adapter must preserve a page number, exact quotation, source-rendered amount, normalized value, concept ID, tax year, and extractor identity.
5. `add_candidate` verifies scope, page existence, verbatim quotation, and exact numeric normalization before persisting the candidate.
6. Conflict detection compares candidates within the same tenant, taxpayer, tax year, concept, unit, and source key. It never chooses a winner.
7. An authorized reviewer records an approve/reject event with reviewer identity and rationale.
8. Only approved, conflict-free facts may be adapted into the verified `FactValue` inputs used by the graph execution planner. That adapter is a subsequent milestone and must retain evidence IDs.

## Data model

- **EvidenceDocument** — immutable document identity, scope, tax year, document type, file digest, size, storage key, receipt time, and extraction status.
- **EvidencePage** — extracted text keyed by evidence ID and 1-based page number.
- **FactCandidate** — proposed normalized fact and its source locator, including a source key (such as payer EIN, account, or property) so separate W-2 employers or accounts can be aggregated without being mislabeled as conflicts.
- **FactConflict** — set of competing candidate IDs and values for a single fact key.
- **FactReviewEvent** — append-only reviewer decision and rationale.

## Trust and security boundaries

- Public IRS source PDFs and taxpayer evidence use separate storage paths and metadata tables.
- The repository requires explicit scope arguments, but it is not an authentication system. Callers must derive tenant and taxpayer IDs from an authenticated authorization context; client-supplied IDs alone are not authorization.
- The current local vault uses filesystem permissions and integrity checks, not application-level encryption. Production deployment must add encrypted object storage, encrypted database volumes, key management, malware scanning, retention/deletion controls, access audit logs, authentication, RBAC, and tenant-isolation testing before handling real taxpayer documents.
- PDF text extraction is not OCR. Scanned pages remain marked for OCR.
- No document classifier or AI fact extractor is claimed as complete. Candidate creation currently requires an extraction adapter to provide grounded source quotes and values.
- No candidate is automatically promoted to a verified tax fact. No tax calculation or filing is performed by this evidence layer.

## Not yet implemented

- Authenticated document upload API and taxpayer workspace UI.
- Malware scanning, file quarantine, encryption/key management, and production retention controls.
- OCR for scanned documents.
- W-2/1099/K-1/broker statement/property document parsers and model-assisted extraction.
- Reviewer queue UI and reviewer identity integration.
- Approved-fact adapter into the graph execution engine with end-to-end lineage.
- Production tenant isolation and security validation.
