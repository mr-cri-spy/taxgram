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
| irs:schedule-se:2025:v1 | Schedule SE (2025) | https://www.irs.gov/pub/irs-prior/f1040sse--2025.pdf | discovered |
| irs:schedule-f:2025:v1 | Schedule F (2025) | https://www.irs.gov/pub/irs-prior/f1040sf--2025.pdf | discovered |
| irs:schedule-8812:2025:v1 | Schedule 8812 (2025) | https://www.irs.gov/pub/irs-prior/f1040s8--2025.pdf | discovered |

The source candidate API returns all 14 records. Candidate status means TaxGram has not yet retrieved, hashed, extracted or reviewed the documents. A listed URL is not a verified source artifact.

## Retrieval and page-level extraction

- Only HTTPS sources on the official-authority host allowlist are accepted; redirects are revalidated.
- PDF MIME type, magic bytes and maximum size are checked.
- Original bytes are stored under a content-addressed SHA-256 key.
- Page-level text is extracted with pypdf and stored as a separate content-addressed JSON artifact.
- Each page keeps its 1-based page number, extracted text, character count and text-presence flag.
- Extraction status is text_extracted, partial_ocr_required or needs_ocr.
- Empty/scanned pages are flagged. TaxGram does not invent OCR text.
- Extraction runs retain source hash, extraction hash, storage key, page count, text count, extractor version and timestamp.
- Retrieval/extraction does not transition a source to source_verified or reviewed.

## Current limitations

The local batch command is implemented but has not been executed against all fourteen IRS URLs in this development run. OCR, managed encrypted object storage, production PostgreSQL operations, semantic extraction, schedule field modeling and human source review remain future work.
