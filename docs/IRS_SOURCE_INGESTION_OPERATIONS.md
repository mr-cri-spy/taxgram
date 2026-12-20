# IRS Source Ingestion Operations

## Purpose

The batch ingestion command retrieves the registered 2025 IRS source candidates from
official allowlisted HTTPS hosts, stores PDFs by SHA-256, extracts text page by page,
stores content-addressed extraction sidecars, and records retrieval/extraction metadata
in the configured TaxGram database. It never approves a source.

## Prerequisites

1. Configure a PostgreSQL database (or a local SQLite database for development).
2. Install TaxGram: `pip install -e '.[dev]'`.
3. Apply migrations: `alembic upgrade head`.
4. Set `DATABASE_URL`.
5. Ensure the source and extraction directories are on persistent, access-controlled
   storage. Defaults are `./data/irs-source-documents` and `./data/irs-extractions`.

## Run

```bash
export DATABASE_URL='postgresql+psycopg://...'
export TAXGRAM_SOURCE_STORE='./data/irs-source-documents'
export TAXGRAM_EXTRACTION_STORE='./data/irs-extractions'
taxgram-ingest-irs
```

The command processes the complete registered source catalogue (Form 1040, its
instructions and twelve supporting schedules). It prints one result per source,
including source and extraction hashes, storage keys, page counts and OCR status.

## Interpret the result

- `retrieved` means the official PDF was fetched and stored; it is not a reviewed source.
- `text_extracted` means every PDF page yielded searchable text; it does not establish
  that extracted content is accurate or legally authoritative.
- `partial_ocr_required` means at least one page has no searchable text and needs OCR.
- `needs_ocr` means no page yielded searchable text.
- `failed` means retrieval or extraction failed; inspect the recorded error and retry
  only after diagnosing the cause.

Never promote a source to reviewed based solely on a successful HTTP response or a
successful text-extraction run. A reviewer must compare the stored PDF, digest, source
identity, tax year, relevant pages and extracted text with the official IRS publication.

## Tax-table candidate

After the Form 1040 instructions source has been retrieved and extracted, use the
`taxgram-tax-table` command documented in `IRS_TAX_TABLE_INGESTION.md`. The generated
tax-table file remains a candidate. The 2025 table occupies printed pages 68–80 of the
instructions; physical PDF pages are numbered separately from printed footer pages.
