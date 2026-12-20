# IRS Tax Table Ingestion

## Purpose

The tax-table parser converts row-oriented extracted text from the official IRS Form 1040
instructions into `TaxTableRow` records. It supports the four individual filing-status
columns and retains tax year, source ID, interval bounds, tax amount and stable row identity.

## Input contract

Each extracted row must be represented as one line with six integer columns:

`at_least  less_than  single  married_filing_jointly  married_filing_separately  head_of_household`

The parser ignores headers, page footers and non-row text. It then requires:

- Exactly the expected $0–$100,000 coverage in $50 intervals.
- No duplicate or missing intervals.
- No malformed or out-of-range intervals.
- Non-negative tax amounts.
- Non-decreasing tax amounts within each filing-status column.
- Four status values for every income interval.

If PDF extraction changes the row layout, the parser fails closed rather than guessing how values align. The ingestion pipeline must preserve the original PDF, its SHA-256 digest, page-level extracted text and extractor version alongside the parsed records.

## Governance boundary

Parsing is not source approval. The resulting rows remain candidate data until the source artifact
and extracted table are reviewed against the official IRS publication. The rule registry must
still require the cited source to be registered, reviewed and applicable to the tax year before
a tax-table rule can execute.

## Tests

Tests generate a complete synthetic 2,000-interval table to validate parser coverage and failure
cases, and pin the known 2025 Single $42,750–$42,800 row value of $4,895. These are parser tests,
not a claim that the complete IRS table has already been retrieved, parsed or approved in the
production source registry.


## Candidate-generation command

After the official Form 1040 instructions PDF has been retrieved and extracted by the normal
source-ingestion CLI, run:

```bash
taxgram-tax-table \
  --extraction-json ./data/irs-extractions/<content-hash>.json \
  --source-id irs:form1040-instructions:2025:v1 \
  --tax-year 2025 \
  --first-pdf-page 69 \
  --last-pdf-page 81 \
  --output ./data/review/irs-2025-tax-table-candidate.json
```

The PDF page range is 1-based physical PDF page numbering, not the printed footer numbering.
The default range corresponds to printed pages 68–80 in the 2025 instructions PDF. The command
requires all selected pages to have searchable text and a fully extracted source sidecar. It
writes a candidate JSON file with source and extraction hashes; it does not write to the
approved rule registry or mark any IRS source as reviewed.


The parser's 2025 golden row is checked against the IRS Instructions for Form 1040 (2025),
printed page 72, taxable-income interval $42,750–$42,800: Single $4,895, MFJ $4,656,
MFS $4,895 and HOH $4,793. Official source:
https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf
