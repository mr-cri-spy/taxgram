# Authenticated Taxpayer Evidence Upload API

## Endpoint

`POST /v1/taxpayers/{taxpayer_id}/evidence`

Multipart fields:

- `file`: PDF file, maximum 20 MiB.
- `tax_year`: four-digit tax year.
- `document_type`: one of the evidence vault's supported document types (for example `W2`, `1099_INT`, `1099_B`, `K1`, or `BROKER_STATEMENT`).

The caller must present a valid OIDC bearer token. The tenant ID is taken from the verified token; it is never accepted from the request. The requested taxpayer must be explicitly present in the caller's verified `taxpayer_ids` grant. Only callers with the `taxpayer` or `preparer` role can upload. Reviewer-only and admin-only tokens cannot upload through this endpoint.

## Enablement

Uploads are disabled by default. An operator must explicitly configure:

- `TAXGRAM_EVIDENCE_UPLOAD_ENABLED=true`
- `DATABASE_URL` pointing to a migrated TaxGram database.
- `TAXGRAM_EVIDENCE_STORE` pointing to a private, access-controlled evidence store.

The default vault limit is 20 MiB per PDF and 500 pages. The endpoint does not accept a tenant ID from the caller and validates PDF magic bytes, size, page count and storage scope in the evidence vault.

## Response and review

The response includes the immutable evidence ID, tax year, document type, SHA-256 digest, extraction status and page counts. It explicitly reports `review_required=true` and `fact_extraction_performed=false`.

Upload does not extract tax facts, approve facts, determine tax treatment or run calculations. Scanned pages remain marked for OCR. Candidate facts must retain exact page quotations and go through the existing conflict-preserving human review process before they can be used as calculation inputs.

## Safety boundary

The endpoint is protected by OIDC authentication and taxpayer-grant checks and is disabled unless durable storage is configured. It is not by itself production approval. Before enabling it for real taxpayer data, operators must use encrypted persistent storage and database volumes, managed keys, malware scanning/quarantine, access auditing, retention/deletion controls, backup/restore testing, rate limiting, and independent security review. Do not enable uploads on the free ephemeral Render demonstration service.
