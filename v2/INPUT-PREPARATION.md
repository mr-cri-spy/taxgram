# Private input preparation for 2025 joint returns

Use a restricted local checkout, Python 3.12 and trusted teaching files. Install
v2/requirements.txt from the repository root. Keep case folders outside Git.
Run these commands from v2. The first archive must contain only PDFs under
2025-FromAccount. Choose a new output directory.

    python prepare_inputs.py /private/inputs.zip /private/run01

Read review.json for input amounts in cents, source hashes and box locators,
calculation dependencies, versions, holds, open questions and omitted fields.
Open incomplete.pdf beside the report. A blank has no asserted value.
Only after saving both files, compare the independent 2025-ToAccount archive
for the same case. The operator must establish that the reference belongs to it.

    python compare_inputs.py /private/run01 /private/references.zip

The comparator checks the PDF hash and compares report amounts to mapped
reference widgets. It does not validate coordinates visually or detect every
missing line. No output PDF or case data belongs on the preview service.

This path uses the existing restricted MFJ1 parser, including its specific
statement counts, covered trade categories and provisional ownership checks.
It selects layouts with available fields. It cannot establish all filing
requirements. Confirm dates, ownership, eligibility and the complete inventory
before relying on any figure. The second arithmetic implementation shares the
same assumptions. Professional rule approval, tenant access controls, isolated
parsing of untrusted files, and complete return validation are outstanding.
