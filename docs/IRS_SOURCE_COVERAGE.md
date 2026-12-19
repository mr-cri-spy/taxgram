# IRS Source Coverage — 2025 Form 1040 Family

## Candidate source inventory

TaxGram registers the following 2025 IRS documents as source candidates. The official IRS prior-year PDF directory lists the supporting schedule filenames and titles. See the [IRS prior-year PDF directory](https://www.irs.gov/downloads/irs-prior) and [IRS prior-year directory listing](https://www.irs.gov/downloads/irs-prior?order=name&page=16&sort=desc).

| Source ID | Document | Official PDF URL | TaxGram status |
|---|---|---|---|
| irs:form1040:2025:v1 | Form 1040 (2025) | https://www.irs.gov/pub/irs-prior/f1040--2025.pdf | discovered |
| irs:form1040-instructions:2025:v1 | Instructions for Form 1040 (2025) | https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf | discovered |
| irs:schedule1:2025:v1 | Schedule 1 (2025) | https://www.irs.gov/pub/irs-prior/f1040s1--2025.pdf | discovered |
| irs:schedule1a:2025:v1 | Schedule 1-A (2025) | https://www.irs.gov/pub/irs-prior/f1040s1a--2025.pdf | discovered |
| irs:schedule2:2025:v1 | Schedule 2 (2025) | https://www.irs.gov/pub/irs-prior/f1040s2--2025.pdf | discovered |
| irs:schedule3:2025:v1 | Schedule 3 (2025) | https://www.irs.gov/pub/irs-prior/f1040s3--2025.pdf | discovered |
| irs:schedule-a:2025:v1 | Schedule A (2025) | https://www.irs.gov/pub/irs-prior/f1040sa--2025.pdf | discovered |
| irs:schedule-b:2025:v1 | Schedule B (2025) | https://www.irs.gov/pub/irs-prior/f1040sb--2025.pdf | discovered |
| irs:schedule-c:2025:v1 | Schedule C (2025) | https://www.irs.gov/pub/irs-prior/f1040sc--2025.pdf | discovered |
| irs:schedule-d:2025:v1 | Schedule D (2025) | https://www.irs.gov/pub/irs-prior/f1040sd--2025.pdf | discovered |
| irs:schedule-e:2025:v1 | Schedule E (2025) | https://www.irs.gov/pub/irs-prior/f1040se--2025.pdf | discovered |
| irs:schedule-8812:2025:v1 | Schedule 8812 (2025) | https://www.irs.gov/pub/irs-prior/f1040s8--2025.pdf | discovered |

The source candidate API returns all 12 records. Candidate status means TaxGram has not yet retrieved, hashed, extracted or reviewed the documents. A listed URL is not a verified source artifact.

## Why these schedules

This first schedule set covers explicit Form 1040 references for additional income and adjustments (Schedule 1), additional deductions (Schedule 1-A), additional taxes (Schedule 2), additional credits/payments (Schedule 3), itemized deductions (Schedule A), interest/dividends (Schedule B), business income (Schedule C), capital gains (Schedule D), supplemental income/loss (Schedule E) and child/dependent credits (Schedule 8812).

This is an initial source coverage set, not a claim that every possible supporting form is present.

## Retrieval and review lifecycle

- Only HTTPS sources on the official-authority host allowlist are accepted.
- PDF magic bytes, MIME type and configurable maximum size are checked.
- Redirects are revalidated against the allowlist.
- Original bytes are stored under a content-addressed SHA-256 key.
- Existing objects are re-hashed before reuse.
- Writes use a temporary file, fsync and atomic replace; file permissions are restricted.
- The batch command is `python -m taxgram.cli`; it continues after individual source failures and reports a per-source result.
- Successful retrieval hashes and timestamps are persisted in the SQL source registry.
- Retrieval does not transition a source to `source_verified` or `reviewed`. Human review remains a separate step.

## Current limitations

The source-document store is a local filesystem adapter. The batch command is implemented but has not been executed against all twelve IRS URLs in this development run. Managed object storage, production PostgreSQL operations, extracted text storage and background extraction workers remain future work.
