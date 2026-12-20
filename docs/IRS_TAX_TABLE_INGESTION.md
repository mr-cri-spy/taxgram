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
