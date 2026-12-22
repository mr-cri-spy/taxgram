# Client evidence review pilot

Use the public /sample route only for fictional training. The isolated exercise server has no client vault routes. The full application serves /clients.html.

## Private environment

Use an HTTPS identity gateway with same-origin sessions, CSRF protection and a verified bearer token forwarded to the FastAPI application. Do not accept an identity header from the browser. Set TAXGRAM_OIDC_ISSUER, TAXGRAM_OIDC_AUDIENCE and TAXGRAM_OIDC_JWKS_URL. Issue an opaque tenant_id, explicit taxpayer_ids and roles in verified claims. Create a client by assigning a fresh unique taxpayer grant in the firm's identity provider. Never reuse IDs. No public signup.

Run Alembic migrations against DATABASE_URL. Set TAXGRAM_EVIDENCE_STORE to an access-controlled private durable directory outside the web root. Use synthetic tests before enabling TAXGRAM_EVIDENCE_UPLOAD_ENABLED=true. Both the DB and filesystem contain sensitive data. This pilot requires operator-managed encryption, backups, retention, isolation of PDF processing, malware screening, rate limits and log redaction before real use.

## Verify a case

1. Sign in as a preparer and select an assigned client. Check the empty register. Upload 2025 input PDFs as From-Account, then preparer copies separately as To-Account. Only a preparer may attach a reference. Clients see input receipts only. Reviewers have read access.
2. Compare supported W-2 and 1099-INT/DIV boxes with five 1040 lines. The mapping is layout-specific. A matching sum is provisional. Verify the owner, year and source boxes manually. Image-only inputs use the optional scan review below. Filing status inference, K-1 allocation and complete tax computation remain outside scope.
3. Multiple sources for a line block that sum pending an explicit decision on each. Include distinct payers or exclude superseded records. Refresh discards unsaved edits. Saved selections never approve a return.
4. Check a second client and a second firm. No previous values should appear. Test denied grants and disabled configuration. Keep each case within 100 documents and 100 MB for this synchronous review. Storage is persistent even if preview fails.

Automation tests are in tests/test_case_review.py. Production approval requires an independent privacy and tax review.

## Schedule review

The public /sample#schedules case uses synthetic fixtures only. In the private pilot upload the supported 2025 1099-Bs, 1099-DIV and partnership K-1s as inputs, and any 8949, 8582, D, E, Schedule 1 and 1040 as preparer copies. Include each distinct K-1 after review. The date comparison supports one A lot and one D lot, paired by category and exact proceeds and basis against the first 8949 row per page. Confirm security identity separately. Check carryovers and other transactions. The previews assume no additional amounts on intervening lines. They do not calculate adjusted sales or final net loss limits.

Box 4c is counted once after checking 4a plus 4b. Nonzero rental activity blocks the partnership result. A separate illustration may show the effect of zero allowed rental loss. No deduction decision is made from a prepared 8582. Obtain outside basis, participation, at-risk and prior carryover evidence. Existing CLI archives need reimport in a fresh case for the new mappings. The web review reads the original PDFs on each request.

## Private reviewer history

After the normal database migrations, run `python -m taxgram.review_ledger` once with the private DATABASE_URL set. This creates the optional taxgram_document_decisions table if missing. Grant the application SELECT and INSERT only on this table. Protect and back up reasons and actor IDs as private data. Without this table the preview remains available and saving is disabled. The synthetic service has no private routes.

Only assigned reviewers may record a reason and document selection changes. The server scopes history to firm, client and year and checks both the document snapshot and revision. Reload after a conflict. Uploading while editing clears the unsaved preview. The panel lists the latest 20 revisions. The evidence snapshot covers content and document roles at read time. Concurrent uploads may complete during a save and are detected on the next refresh. This is a decision history, not a signed filing approval.

The 2025 income check adds selected wages, taxable interest, ordinary dividends, capital gain and Schedule 1 income in the illustrative zero-allowed-rental-loss case. Qualified dividends are already part of ordinary dividends. The preparer amount is comparison-only. Lines 1z and 9 remain blocked until the additional wage and taxable distribution fields are supported and confirmed. Check date conflicts and loss limits separately.

## Review plan and client request

Open /sample#schedules and choose Try revised 8949. The simulation replaces the reference with a new version and keeps the original marked superseded. The trade dates now agree. The rental question stays open and the income illustration stays unchanged. Restore the original to replay the comparison.

The private staff screen derives suggestions from the current document selection. Verify them against the detailed queue. Only selected, fixed wording enters the clipboard on explicit copy. Review the text and confirm a secure client channel before sharing it. Nothing is sent by TaxGram. Internal actions, names, dollar amounts, filenames, reviewer notes and client identifiers stay out of the draft. The suggestions cover selected conflicts and do not certify completeness.

Refresh evidence compares basic candidates, action titles, document count and the income illustration with the last view in this tab. Switching clients or resetting clears this comparison and question choices. An absent warning can also reflect missing evidence. Recheck source coverage. Only the separate reviewer decision ledger is persistent.

## Supplemental evidence

The 2025 reviewer screen compares selected mortgage interest, property tax payments and gift records with Schedule A lines 8a, 5b and 11. Check payment year, account ownership, overlapping annual and single receipts, eligibility, adjustments and completeness. Multiple sources require explicit inclusion. Preparer references never enter candidate arithmetic. Use /sample#schedules for a fictional difference.

Page and field observations cover selected templates only. Counts mean at least one mapping per document. They do not measure tax accuracy. An insurance responsibility, optical charge or prescription amount is not proof of unreimbursed payment. Form 5498-SA box 2 is informational. Verify form year, revision and account type. Unrecognized templates and scans require manual reading. Reimport old offline archives separately for new mappings.

## Preparer checks

Only reference documents participate. Compare the supported single-page 2025 printed 1040-V Dollars region against the selected preparer 1040 page 2 line 37. Multiple active copies block this comparison. Verify version, partial payments and actual payment records independently. The comparison never updates tax or payment fields.

For the November 2024 Form 8867 template, inspect the year field, four benefit checkboxes and question 15. Blank or mismatched years require confirmation. Inconsistent appearance and value states block extraction. A positive certification does not validate the underlying answers. Both checks remain internal and require manual review.

## Investigation workspace

Open /sample#investigate to compare two hypothetical replacement amounts against the same synthetic source. The first illustration changes broker cost basis by $500 in each direction. The private version is available to authorized staff through Compare scenarios on a supported case. Input amounts use cents internally. The server reconstructs the assigned review and rejects changed snapshots. Each branch receives its own copy of the active selections. No simulated amount is written to the evidence vault or decision history.

Only listed source fields are editable. The table shows changed graph values in dependency order. Signed basis is displayed as a subtraction. The conditional income illustration assumes zero allowed rental loss and no additional income. Schedule A, qualified dividends and withholding can change independently of this illustration. Review blocked outputs and supporting records separately. These estimates do not compute the final liability. Refreshing or changing clients discards scenarios.

## Evidence copilot

Open /sample#ask for a synthetic walkthrough. Ask “Why is line 9 on hold?”, “Trace capital gains” or “Check gifts”. All topics lists supported fields in the active 2025 graph. The review queue includes internal actions. For each supported line, the server walks computational dependencies and lists comparison documents separately. The IRS links lead to forms for independent checking. Expand the calculation trace for intermediate values.

Questions are matched in the browser using fixed rules. They do not go to an AI provider or the application server. The answer uses the loaded preview. Refresh before relying on changes made elsewhere. Hypothetical scenarios, filing decisions and personalized tax advice are outside this feature. Private access requires a staff role and the assigned client grant. The receipt-only taxpayer view omits the answer book.

## Firm review queue

Open /sample#firm for a synthetic walkthrough. Assign a case to yourself, record triage, and try a revised 8949. The case moves to Recheck. The synthetic queue keeps assignments in page memory only. Reloading clears them.

For private use, after the normal migrations and reviewer ledger setup run `python -m taxgram.assignments` once with the protected DATABASE_URL set. Give the application SELECT and INSERT on taxgram_case_work. Without this table the dashboard is read-only. Use /clients.html#firm with staff credentials. Only reviewers can claim unowned work and only the owner can change stage or release it. A second reviewer can claim after release. Ownership does not grant client access or replace the existing review decision policy. Reassign cases before removing a reviewer’s access.

The queue requests one summary per assigned client with at most two requests in flight per tab. Each request parses the active case using saved decisions. For large portfolios this can be slow. Refresh after uploads or decisions. Revision conflicts require a refresh. The evidence snapshot is checked at read time. If evidence changes during a write, the next refresh shows Recheck. History displays the latest eight changes. Keep identities and workflow metadata private.

Priority indicates selected discrepancies, conflicting documents or K-1 checks. It is a workflow signal, not a tax risk score. The progress bar counts basic field matches only. Triaged records a reviewer's workflow milestone. It leaves unresolved checks visible and never authorizes filing. No notifications are sent.

## 2025 document intake

Open /sample#intake for a four-stage synthetic walkthrough. The demo simulates a repeat submission, then shows a second W-2, a hold and the reviewer selection. It does not accept actual files.

The private client screen submits each PDF to POST /v1/private/clients/{client}/2025/intake. The identity gateway must enforce user grants, upload limits and CSRF protection. Select the evidence role deliberately. Only preparers can attach comparison copies. Review receipts individually. The batch is not atomic. A rejected file does not undo successful uploads. The browser refreshes the case at the end of each batch. Other tabs must refresh separately.

Exact repeats use a SHA-256 comparison within firm, client and year. Conflicting role submissions are rejected. Intake serializes requests per process. For multi-worker environments add database-level serialization across **all** ingest paths before production use. Older direct evidence routes are not covered by this intake lock. Review limits are 100 documents and 100 MB per case, 20 MiB and 100 pages per PDF. Use an isolated parser and malware screening before handling live data.

For selected 2025 W-2, 1099-INT and 1099-DIV layouts, payer and recipient identifiers are compared transiently during review. Only document links and changed boxes are returned as matching signals. Filenames do not establish identity. Matching identifiers can represent different accounts. A changed amount never proves replacement. Include distinct accounts separately or exclude superseded evidence after verification. Multiple sources hold affected sums until selections are explicit. Recognized correction markers on supported 1099s prompt review. W-2c and marked 1099-B require manual reconciliation. No W-2c amount is automatically substituted. Unknown layouts or scans require manual review. Classification does not verify client identity or tax year across every layout.

## Client document portal

The synthetic exercise at /portal runs entirely in page memory using fictional data. Switch between roles to try a submission, correction, resubmission and acceptance. Restart or reload to clear the example. There are no real upload controls on this route.

Private setup uses the protected service and identity gateway described above. After database migrations run `python -m taxgram.portal` with the private DATABASE_URL. The optional taxgram_portal_events table needs application SELECT and INSERT privileges. Apply the same protection, retention and audit policy as for private evidence. Without this table requests are disabled. Use separate staff and taxpayer principals. Combined staff and taxpayer grants use the staff view. The gateway must enforce CSRF controls, TLS, verified client grants, rate limits and isolated PDF scanning. Files can be downloaded by scoped staff. Inspect untrusted PDFs only in a controlled viewer.

Open /portal.html or use Document requests in the firm queue. A reviewer selects a predefined topic and posts the request to that case. No email is sent. Preparers have read access. The taxpayer can upload PDFs and select one or more current case inputs. Upload stores each document immediately. Submit for review attaches the selected set to the specific topic. Refresh or changing clients clears unsent selections while preserving uploaded documents. A reviewer can accept a submission, return it with a fixed reason or reopen an accepted request. Submitting a correction replaces the request's attachment list. Prior events and originals are retained. The private workflow records the actor, UTC time and revision and rejects stale transitions. Only request fields, safe filenames and scoped attachment identifiers are shown to the client.

Use the Submitted filter in the private firm queue to find new responses. Refresh after activity elsewhere. Acceptance and request counts measure collection progress only. Reviewers must still resolve document selections and tax treatment independently. A portal response does not automatically exclude previous evidence, clear graph holds or approve filing.


### Reviewer-approved reminders

Refresh the firm queue and select **Reminders due**. Open Document requests to preview each reminder. **Approve and post reminder** publishes it immediately on that request in the client portal. Clients see the reminder on their next load or refresh. The pilot sends no email or SMS and runs no background job.

The server computes eligibility on read and checks again at approval. Requested and correction items qualify after seven full days in UTC. Each approval starts a new seven-day reminder interval. The original waiting time stays visible under Client follow-up. Submission ends that waiting period. If a revision changes while you are working, refresh before retrying.

Staff can expand **Request activity** to see the case’s request revisions, actors, times, correction reasons and attachment counts. Clients receive no staff history. A reminder appends a revision with the same open state, reason and attachment IDs. Reserve consecutive identical open states for this action. No schema migration is required for an existing portal.

In the synthetic /portal walkthrough, switch to reviewer, approve the wage reminder and switch back to client. Restart clears the example.

### Checking client continuity

The private portal and review page retain the selected client in the current browser history entry. Reloading rechecks the client's assignment. The Workspace link returns to the selected case. If the client is unavailable, choose an assigned workspace before opening records. The selection does not grant access.

Run the optional browser checks after installing the project with its dev dependencies.

```sh
python -m pip install playwright
python -m playwright install chromium
python -m pytest -q tests/test_portal_browser.py
```

Set `TAXGRAM_CHROMIUM` to use an existing Chromium executable. The checks use isolated browser sessions, an in-process FastAPI app, a temporary SQLite database and temporary file storage. A test gateway supplies signed synthetic bearer tokens. The application verifies the signature and claims against a local test key set. Tests cover reminder approval, correction and acceptance, case navigation, access changes and sample portal isolation. They do not exercise a deployed identity gateway.

### Session expiry and assignment changes

Private API responses must return HTTP 401 for an expired session or 403 for denied access. Configure the gateway to return those statuses directly on API requests. A redirect to an HTML login page does not trigger these controls.

On either response, the active page clears case details and client choices. The firm queue stops loading further cases and a batch upload stops before sending the next file. Already stored files remain in the vault. After signing in, reload the workspace and review receipts before retrying any uploads. A denied action is never replayed automatically.

This behavior depends on the next API response. It does not detect expiry in an idle tab or sign the user out on other devices. Before using private data, repeat these checks on a protected staging service with separate test identities and the actual gateway.

### Compare statements and trace the line preview

Open the synthetic `/sample` case. Choose **Preview #1 only** to compare the original wages with the preparer copy. Choose **Preview #2 only** to see wages rise by $500 while withholding stays at $5,100. Each line links to the contributing document numbers and the comparison copy. **Reset this pair** restores its saved selections or the initial pending state. Neither preview records a decision.

In private staff review, the comparison groups supported W-2, 1099-INT and 1099-DIV inputs linked by the existing payer and recipient check. Upload order does not establish a replacement. Check the account, year and correction status. For separate accounts, choose the appropriate decisions individually in the register. A pair preview updates both whole-document selections and leaves unrelated decisions in place. Use the reviewer history panel to record the changes with a reason. The earlier document remains available for comparison after exclusion.

If a retained statement lacks a box found on a related statement, the line remains on hold even when other inputs match the copy. An explicit zero is a value. Groups of three or more, incomplete pairs and 1099-DIV pairs with changed or unknown box 2a require individual review. W-2c remains a manual workflow. A match is limited to the mapped source amounts and does not approve a return.

### Find missing evidence and approve a request

Open `/sample#gaps` for a fictional bank statement walkthrough. Approve the sample request and try the $280 statement. The $310 preparer copy leaves a $30 discrepancy. Try the corrected statement, then accept it to close the check. The example is stateless. It only simulates the portal interaction.

In private review, use **Firm queue → Evidence gaps**. These checks cover W-2 wages and withholding, 1099-INT interest and 1099-DIV dividends for the supported 2025 layouts. They look for nonzero amounts on one selected Form 1040 with no corresponding mapped input. Blank lines, zeros and ambiguous reference returns do not trigger requests. An existing, excluded or unrecognized file can require manual inspection. Check the actual source before requesting a form. This limited check cannot determine every document a taxpayer needs.

A reviewer can approve a fixed request for the case from the saved review. No amount, filename, free text or private note is included in that request. The portal must be initialized. No message is sent outside the portal. Approval rechecks the evidence snapshot, review revision and topic. Existing requests continue through the portal without a duplicate. The pilot serializes approvals with the case intake and decision routes inside a single process. Multi-worker deployments still require database-level coordination.

Reload after a response. TaxGram compares the submitted files against the active inputs and the selected copy. A match awaits acceptance in the document portal. A discrepancy, a hold or different attachments require review even after a portal acceptance. The check closes only when accepted attachments cover exactly the active inputs for the topic and the amounts agree. Reopening the request or changing the evidence can put the check back in the queue. A closed check does not approve the return.

## Review an image-only statement

Open `/sample#scan` for a synthetic W-2. The exercise builds a fixed image-only PDF, renders page 1 locally and runs English Tesseract. The process caches the fictional result. Check the highlights, confirm both boxes and the source details, then choose **Apply verified sample**. The preview updates lines 1a and 25a. Reset restores the hold. This stateless simulation accepts no document uploads and records no approvals.

### Private pilot

1. Prepare an isolated staging environment with synthetic subjects and the protected database and evidence vault described above. The Docker images include Poppler, Tesseract English, fonts and Linux process limits. For local tests install the same tools, including `pdftoppm`, `prlimit` and the English language data.
2. Run `python -m taxgram.scan_review` once with the private DATABASE_URL set. Grant the app SELECT and INSERT on `taxgram_scan_reviews`. Enable `TAXGRAM_SCAN_ENABLED=true` only on the private pilot. Leaving it off disables scan actions. Existing verified amounts remain part of the review until withdrawn or excluded.
3. Upload an image-only, single-page 2025 input PDF. Open **Firm queue → Scan review**. An assigned preparer or reviewer can select **Inspect scan**. The page image is returned in the staff response with private no-store caching. Raw OCR text, images and amounts are absent from queue summaries. The taxpayer view remains receipt-only.
4. Check the taxpayer, tax year, statement type, correction status and every highlighted box against the original. The 0–100 scores describe Tesseract's reading of each amount token. They are not calibrated probabilities or accuracy estimates. An assigned reviewer can correct dollar amounts in the private screen. Edits reset the confirmation boxes. Only a verified reading enters the line preview, subject to normal selection and conflict rules. Reviewers can withdraw verification without deleting the original or prior revisions.
5. Recheck the document against other inputs and any preparer copy. Verification does not identify duplicate accounts, automatically supersede evidence or authorize filing. Any change to a verified reading changes the case evidence snapshot. Refresh other sessions before acting.

Supported layouts have distinct, labeled amounts for W-2 boxes 1 and 2, 1099-INT box 1 or 1099-DIV boxes 1a and 1b. The pilot requires every supported box for the recognized form, with a unique decimal amount. Unknown years, correction headings, W-2c, conflicting or missing readings, rotated or difficult layouts, other fields and multi-page scans require manual review. An image can contain a wrong but plausible reading. This pilot has no handwriting or general layout guarantee.

Private scans run on demand with one recognition job per process. Each tool has CPU, memory and wall-time limits. These limits do not isolate untrusted PDF processing. Use a sandboxed worker with restricted filesystem and network access, scanning, resource quotas, retention controls and independent review before any real taxpayer rollout. The private audit table holds original amount readings, scores, coordinates, reviewer identity, verified amounts and UTC timestamps. Protect it like the evidence vault. The server checks the original PDF digest, recognition fingerprint, decision version and case snapshot before applying amounts.

Run `python -m pytest -q tests/test_ocr.py tests/test_portal_browser.py` with Playwright and Chromium installed. Tests requiring native OCR tools or Playwright can skip when those dependencies are missing.

### Reconcile multiple statements

Open `/sample#reconcile` on the synthetic server. Harbor confirmed that #3 replaces #1 and #2. Select #3 and #4, then choose **Preview selection**. Line 1a combines $52,500 and $12,000. Line 25a combines $5,100 and $900. Try #1 and #4 instead to see a $500 wage shortfall with unchanged withholding. Resetting the group clears the preview. This route accepts only a four-character selection over fixed fictional inputs.

In private staff review, select all current statements of the same type together. Preview applies to every statement shown in that group. Unchecked statements remain available as excluded evidence. Check the original documents and all accounts, including any 1099-DIV box 2a activity. If multiple preparer returns are present, explicitly choose a single copy to compare.

- Intake already detects repeated file bytes. Different files with the same complete set of mapped boxes can be possible duplicates. Payer and recipient comparisons stay within one case. Scans can lack identifiers. Equal amounts alone never trigger automatic deletion or replacement.
- The supported input groups are W-2, 1099-INT and 1099-DIV. Statements with distinct known payer or recipient identities are independent. Review changed amounts and marked corrections. Multiple retained statements with identical mapped amounts, possible corrections or the same W-2 identity require confirmation of separate sources for each overlapping input. A retained missing box holds the corresponding line. W-2c and unsupported forms still require manual review.
- Only confirm separate sources after checking the originals. A reviewer records the reason and choices in the existing ledger. The decision value `distinct` means an included source explicitly confirmed as separate. If the evidence set or an OCR revision changes, saved separate-source confirmations return to pending. The audit history remains available. No new database table is required.
- A match checks the supported boxes against a preparer copy. It cannot establish completeness, tax treatment or filing readiness.
