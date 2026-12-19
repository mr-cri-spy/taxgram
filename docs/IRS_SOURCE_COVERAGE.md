# IRS Source Coverage — Initial Tax Year

## Initial candidate sources

The initial 2025 source candidates are taken from the uploaded DragData archive's IRS source register:

| Source ID | Document | Official URL | Tax year | TaxGram status |
|---|---|---|---:|---|
| irs:form1040:2025:v1 | Form 1040 (2025) | https://www.irs.gov/pub/irs-prior/f1040--2025.pdf | 2025 | discovered candidate |
| irs:form1040-instructions:2025:v1 | Instructions for Form 1040 (2025) | https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf | 2025 | discovered candidate |

These are metadata candidates, not newly downloaded or independently reverified TaxGram source artifacts. The source archive reports the URLs as rechecked on 2026-12-15. TaxGram still requires its own retrieval timestamp, content hash, extraction and review event before either record can be treated as usable.

## Document storage contract

- Only HTTPS sources on the explicit official-authority host allowlist are accepted.
- PDF magic bytes and a configurable maximum size are checked.
- Original bytes are stored under a content-addressed SHA-256 key.
- Existing objects are re-hashed before reuse.
- Writes use a temporary file, fsync and atomic replace; file permissions are restricted.
- Taxpayer evidence is not accepted by this source-document store.

## Current limitations

The source-document store is a local filesystem adapter. No live IRS download, PostgreSQL persistence, object-store encryption or extraction worker is implemented yet. No tax rules or form-field relationships are loaded from these candidates.
