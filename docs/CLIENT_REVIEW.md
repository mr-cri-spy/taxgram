# Client evidence review pilot

Use the public /sample route only for fictional training. The isolated exercise server has no client vault routes. The full application serves /clients.html.

## Private environment

Use an HTTPS identity gateway with same-origin sessions, CSRF protection and a verified bearer token forwarded to the FastAPI application. Do not accept an identity header from the browser. Set TAXGRAM_OIDC_ISSUER, TAXGRAM_OIDC_AUDIENCE and TAXGRAM_OIDC_JWKS_URL. Issue an opaque tenant_id, explicit taxpayer_ids and roles in verified claims. Create a client by assigning a fresh unique taxpayer grant in the firm's identity provider. Never reuse IDs. No public signup.

Run Alembic migrations against DATABASE_URL. Set TAXGRAM_EVIDENCE_STORE to an access-controlled private durable directory outside the web root. Use synthetic tests before enabling TAXGRAM_EVIDENCE_UPLOAD_ENABLED=true. Both the DB and filesystem contain sensitive data. This pilot requires operator-managed encryption, backups, retention, isolation of PDF processing, malware screening, rate limits and log redaction before real use.

## Verify a case

1. Sign in as a preparer and select an assigned client. Check the empty register. Upload 2025 input PDFs as From-Account, then preparer copies separately as To-Account. Only a preparer may attach a reference. Clients see input receipts only. Reviewers have read access.
2. Compare supported W-2 and 1099-INT/DIV boxes with five 1040 lines. The mapping is layout-specific. A matching sum is provisional. Verify the owner, year and source boxes manually. No image OCR, filing status inference, K-1 allocation or complete tax computation.
3. Multiple sources for a line block that sum pending an explicit decision on each. Include distinct payers or exclude superseded records. Preview selections are transient. Refresh to discard them. Do not treat these as recorded approvals.
4. Check a second client and a second firm. No previous values should appear. Test denied grants and disabled configuration. Keep each case within 100 documents and 100 MB for this synchronous review. Storage is persistent even if preview fails.

Automation tests are in tests/test_case_review.py. Production approval requires an independent privacy and tax review.
