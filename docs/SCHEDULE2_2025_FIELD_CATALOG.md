# Schedule 2 (Form 1040), 2025 — Extracted Field Catalog

## Authority

Primary source: [IRS Schedule 2 (Form 1040), 2025 PDF](https://www.irs.gov/pub/irs-prior/f1040s2--2025.pdf), a two-page official schedule. The field inventory was extracted from the official PDF and remains unreviewed.

## Coverage

TaxGram models 60 fields across the schedule:

- Part I — Tax: additions to tax (lines 1a–1y), Form 4255 selection checkboxes and amounts, total additions (1z), alternative minimum tax (2) and total Part I tax (3).
- Part II — Other Taxes: self-employment tax and exemption checkboxes, unreported tip/wage taxes, additional Social Security/Medicare tax, IRA/account taxes, household employment taxes, Additional Medicare Tax, net investment income tax, other listed taxes (17a–17z), total additional taxes (18), recapture and section 965 installment items, and total other taxes (21).

Each field carries its tax year, page, line/subfield locator, label, data type, external form references and source ID.

## Printed arithmetic and Form 1040 mappings

- Line 1z adds lines 1a through 1y.
- Line 3 adds lines 1z and 2; the form directs the result to Form 1040 line 17.
- Line 7 adds lines 5 and 6.
- Line 18 adds lines 17a through 17z.
- Line 21 adds lines 4, 7 through 16, 18 and 19; the form directs the result to Form 1040 line 23 (or the specified Form 1040-NR line).

The graph records extracted candidate mappings from Schedule 2 line 3 to Form 1040 line 17 and Schedule 2 line 21 to Form 1040 line 23. The line 20 section 965 installment is not included in line 21 because the printed total does not list it.

## Review state

All fields and relationships remain extracted/unreviewed. The PDF has not yet been retrieved into TaxGram's content-addressed store, hashed and approved through the source-review lifecycle. External references such as Forms 8962, 8936, 4255, 6251, 4137, 8919, 5329, 8959, 8960, 8611, 8889, 8853, 8697, 8866 and 965-A remain external.

## Implementation

- Python catalog: src/taxgram/schedule2.py
- API: GET /v1/forms/schedule-2/2025/fields
- UI: Schedule 2 Explorer
- Graph: source-to-field edges, printed arithmetic and Form 1040 output mappings.
