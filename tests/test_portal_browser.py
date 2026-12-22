"""Optional Chromium tests of the private workflow with in-process, synthetic identities."""
from datetime import UTC, datetime, timedelta
from io import BytesIO
from os import environ
from pathlib import Path
from time import time
from unittest.mock import patch
from urllib.parse import urlsplit

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from taxgram.authn import OIDCAuthConfig, OIDCAuthenticator
from taxgram.case_review import router
from taxgram.evidence import FilesystemEvidenceVault
from taxgram.evidence_ingestion import TaxpayerEvidenceIngestion
from taxgram.evidence_persistence import SQLAlchemyEvidenceRepository
from taxgram.persistence import create_engine_from_url, create_schema

pw = pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).resolve().parents[1] / "frontend" / "public"
ORIGIN = "https://taxgram.test"


@pytest.fixture
def gateway():
    """Provide test-only signed sessions upstream of the real bearer dependency."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(), as_dict=True)
    public.update(kid="synthetic", use="sig", alg="RS256")
    config = OIDCAuthConfig("https://issuer.test", "taxgram-test", "https://issuer.test/keys")
    auth = OIDCAuthenticator(config)
    tokens = {}

    def issue(page, role, *clients, expired=False):
        now = int(time())
        claims = dict(iss=config.issuer, aud=config.audience, sub="synthetic-" + role,
                      tenant_id="test-firm", taxpayer_ids=list(clients), roles=[role],
                      iat=now - 120, exp=now - 60 if expired else now + 600)
        tokens[page] = jwt.encode(claims, key, algorithm="RS256", headers={"kid": "synthetic"})

    with patch("taxgram.auth_dependencies.get_oidc_authenticator", return_value=auth), patch(
        "jwt.PyJWKClient.fetch_data", return_value={"keys": [public]}
    ):
        yield issue, tokens


@pytest.fixture
def sessions(tmp_path, gateway):
    issue, tokens = gateway
    engine = create_engine_from_url(f"sqlite:///{tmp_path / 'cases.db'}")
    create_schema(engine)
    service = TaxpayerEvidenceIngestion(
        FilesystemEvidenceVault(tmp_path / "vault"), SQLAlchemyEvidenceRepository(engine)
    )
    errors = []
    with pw.sync_playwright() as playwright, patch(
        "taxgram.case_review.get_evidence_ingestion", return_value=service
    ), patch("taxgram.portal.datetime", wraps=datetime) as clock:
        clock.now.return_value = datetime(2026, 1, 1, tzinfo=UTC)
        browser = playwright.chromium.launch(executable_path=environ.get("TAXGRAM_CHROMIUM"))

        def session(role, *clients):
            # Each browser context has an independent app. No network listener or login route.
            app = FastAPI()
            app.include_router(router)
            api = TestClient(app)
            page = browser.new_page(viewport={"width": 390 if role == "taxpayer" else 1280,
                                              "height": 850})
            issue(page, role, *clients)
            page.set_default_timeout(4000)
            page.on("pageerror", lambda error: errors.append(str(error)))

            def serve(route):
                req = route.request
                path = urlsplit(req.url).path
                if not req.url.startswith(ORIGIN + "/"):
                    errors.append(req.url)
                    return route.abort()
                if path == "/portal":
                    return route.fulfill(path=ROOT / "portal.html", content_type="text/html")
                if path in ("/clients.html", "/portal.html"):
                    return route.fulfill(path=ROOT / path[1:], content_type="text/html")
                # The synthetic gateway adds a bearer token outside the browser.
                headers = {"content-type": req.headers.get("content-type", ""),
                           "authorization": "Bearer " + tokens[page]}
                res = api.request(req.method, path, content=req.post_data_buffer, headers=headers)
                route.fulfill(status=res.status_code, body=res.content, headers=dict(res.headers))

            page.route("**/*", serve)
            return page

        try:
            yield session, clock
        finally:
            browser.close()
            engine.dispose()
        assert not errors


def click(page, label):
    page.get_by_role("button", name=label, exact=True).click()


def upload(client, name, width):
    writer = PdfWriter()
    writer.add_blank_page(width=width, height=210)
    stream = BytesIO()
    writer.write(stream)
    client.get_by_label("Upload PDF for Wage statements").set_input_files(
        dict(name=name, mimeType="application/pdf", buffer=stream.getvalue())
    )
    pw.expect(client.locator("#msg")).to_contain_text("PDF stored")
    pw.expect(client.get_by_role("checkbox", name=name)).to_be_checked()


def test_reminder_to_corrected_evidence(sessions):
    session, clock = sessions
    reviewer = session("reviewer", "alpha", "beta")
    client = session("taxpayer", "beta")
    reviewer.goto(ORIGIN + "/portal.html#beta")
    reviewer.get_by_label("Request type").select_option("wages")
    click(reviewer, "Post to client portal")
    pw.expect(reviewer.locator(".card")).to_contain_text("Action needed")
    clock.now.return_value += timedelta(days=7)
    reviewer.goto(ORIGIN + "/clients.html#firm")
    reviewer.get_by_label("Filter cases").select_option(label="Reminders due")
    pw.expect(reviewer.locator("#firm section h2")).to_have_text("beta")
    reviewer.get_by_role("link", name="Document requests ↗").click()
    click(reviewer, "Approve and post reminder")
    pw.expect(reviewer.locator("#msg")).to_contain_text("Reminder posted")
    client.goto(ORIGIN + "/portal.html")
    pw.expect(client.locator(".card")).to_contain_text("Reminder")
    upload(client, "original.pdf", 100)
    click(client, "Submit for review")
    pw.expect(client.locator(".card")).to_contain_text("In review")
    reviewer.goto(ORIGIN + "/clients.html#firm")
    reviewer.get_by_label("Filter cases").select_option(label="Submitted")
    pw.expect(reviewer.locator("#firm section h2")).to_have_text("beta")
    reviewer.get_by_role("link", name="Document requests ↗").click()
    reviewer.get_by_label("Reason for correction").select_option(label="Include all pages")
    click(reviewer, "Request correction")
    pw.expect(reviewer.locator(".card")).to_contain_text("Correction needed")
    click(client, "Refresh")
    pw.expect(client.locator(".card")).to_contain_text("Include all pages")
    upload(client, "replacement.pdf", 120)
    pw.expect(client.get_by_role("checkbox", name="original.pdf")).not_to_be_checked()
    click(client, "Submit for review")
    pw.expect(client.locator(".card")).to_contain_text("In review")
    click(reviewer, "Refresh")
    pw.expect(reviewer.locator(".card")).to_contain_text("replacement.pdf")
    pw.expect(reviewer.locator(".card")).not_to_contain_text("original.pdf")
    click(reviewer, "Accept evidence")
    pw.expect(reviewer.locator("#hero")).to_contain_text("1 of 1 requests accepted")
    click(client, "Refresh")
    pw.expect(client.locator(".card")).to_contain_text("Accepted")
    pw.expect(client.locator("body")).not_to_contain_text("synthetic-reviewer")
    assert client.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_workspace_navigation_stays_on_selected_client(sessions):
    session, _ = sessions
    reviewer = session("reviewer", "alpha", "beta")
    reviewer.goto(ORIGIN + "/portal.html#beta")
    pw.expect(reviewer.locator("#client")).to_have_value("beta")
    reviewer.reload()
    pw.expect(reviewer.locator("#client")).to_have_value("beta")
    reviewer.locator("#back").click()
    pw.expect(reviewer.locator("#client")).to_have_value("beta")
    pw.expect(reviewer.locator("#body a").first).to_have_attribute("href", "/portal.html#beta")
    reviewer.reload()
    pw.expect(reviewer.locator("#client")).to_have_value("beta")
    reviewer.locator("#client").select_option("alpha")
    pw.expect(reviewer.locator("#body a").first).to_have_attribute("href", "/portal.html#alpha")
    reviewer.reload()
    pw.expect(reviewer.locator("#client")).to_have_value("alpha")


@pytest.mark.parametrize("path", ["/portal.html#other", "/clients.html#case=other"])
def test_unassigned_link_requires_explicit_selection(sessions, path):
    session, _ = sessions
    page = session("taxpayer", "alpha", "beta")
    calls = []
    page.on("request", lambda r: calls.append(r.url) if "/clients/" in r.url else None)
    page.goto(ORIGIN + path)
    pw.expect(page.locator("body")).to_contain_text("Client unavailable")
    pw.expect(page.locator("#client")).to_have_value("")
    page.reload()
    pw.expect(page.locator("body")).to_contain_text("Client unavailable")
    assert not calls
    page.locator("#client").select_option("beta")
    pw.expect(page.locator("body")).not_to_contain_text("Client unavailable")
    pw.expect(page.locator("body")).to_contain_text(
        "No requests yet" if "portal" in path else "This case is empty"
    )
    assert calls and all("/clients/beta/" in url for url in calls)


def test_sample_reminder_never_contacts_private_api(sessions):
    session, _ = sessions
    page = session("taxpayer", "alpha")
    calls = []
    page.on("request", lambda r: calls.append(r.url) if "/v1/" in r.url else None)
    page.goto(ORIGIN + "/portal")
    click(page, "Switch to reviewer")
    click(page, "Approve and post reminder")
    click(page, "Switch to client")
    pw.expect(page.locator("#view")).to_contain_text("Reminder · Please provide wage statements")
    pw.expect(page.locator("input[type=file]")).to_have_count(0)
    click(page, "Restart")
    pw.expect(page.locator("#view")).not_to_contain_text("Reminder ·")
    assert not calls


def test_expired_session_clears_portal_before_retry(sessions, gateway):
    session, _ = sessions
    issue, _ = gateway
    reviewer = session("reviewer", "beta")
    reviewer.goto(ORIGIN + "/portal.html#beta")
    click(reviewer, "Post to client portal")
    pw.expect(reviewer.locator(".card")).to_contain_text("Wage statements")
    issue(reviewer, "reviewer", "beta", expired=True)
    with reviewer.expect_response(lambda r: r.url.endswith("/portal")) as response:
        click(reviewer, "Post to client portal")
    assert response.value.status == 401
    pw.expect(reviewer.locator("#view")).to_be_empty(timeout=1200)
    pw.expect(reviewer.locator("#client option")).to_have_count(0)
    pw.expect(reviewer.locator("#msg")).to_contain_text("Sign in")
    issue(reviewer, "reviewer", "beta")
    click(reviewer, "Reload portal")
    pw.expect(reviewer.locator(".card")).to_have_count(1)


def test_removed_grant_clears_queue(sessions, gateway):
    session, _ = sessions
    issue, _ = gateway
    reviewer = session("reviewer", "alpha", "beta")
    reviewer.goto(ORIGIN + "/clients.html#firm")
    pw.expect(reviewer.locator("#firm .casecard")).to_have_count(2)
    issue(reviewer, "reviewer", "alpha")
    with reviewer.expect_response(lambda r: "/beta/" in r.url) as response:
        click(reviewer, "Refresh cases")
    assert response.value.status == 403
    pw.expect(reviewer.locator("#firm")).to_be_empty(timeout=1200)
    pw.expect(reviewer.locator("#client option")).to_have_count(0)
    pw.expect(reviewer.locator("#message")).to_contain_text("Access changed")
    click(reviewer, "Reload workspace")
    pw.expect(reviewer.locator("#firm .casecard")).to_have_count(1)
    pw.expect(reviewer.locator("#firm")).not_to_contain_text("beta")


def test_expired_session_stops_batch_upload(sessions, gateway):
    session, _ = sessions
    issue, _ = gateway
    page = session("preparer", "alpha")
    page.goto(ORIGIN + "/clients.html")
    pw.expect(page.locator("#body")).to_contain_text("This case is empty")
    page.locator("#files").set_input_files([
        dict(name=name, mimeType="application/pdf", buffer=b"%PDF-test")
        for name in ("one.pdf", "two.pdf")
    ])
    issue(page, "preparer", "alpha", expired=True)
    sent = []
    page.on("request", lambda r: sent.append(r.url) if "/clients/" in r.url else None)
    click(page, "Store in client vault")
    pw.expect(page.locator("#message")).to_contain_text("Sign in", timeout=1500)
    pw.expect(page.locator("#upload")).to_be_hidden()
    pw.expect(page.locator("#body")).to_be_empty()
    assert len(sent) == 1 and sent[0].endswith("/intake")


def statement(name, title, fields):
    """Small synthetic AcroForm-style PDF for exercising the supported parser slots."""
    from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject
    from pypdf.generic import TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=500, height=700)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                             NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})
    })
    text = DecodedStreamObject()
    text.set_data(f"BT /F1 12 Tf 20 660 Td ({title}) Tj ET".encode())
    page[NameObject("/Contents")] = text
    page[NameObject("/Annots")] = ArrayObject([
        DictionaryObject({NameObject("/Subtype"): NameObject("/Widget"),
                          NameObject("/T"): TextStringObject(key + "[0]"),
                          NameObject("/V"): TextStringObject(value)})
        for key, value in fields.items()
    ])
    stream = BytesIO()
    writer.write(stream)
    return dict(name=name, mimeType="application/pdf", buffer=stream.getvalue())


def test_source_pair_preview_and_reviewer_history(sessions):
    session, _ = sessions
    preparer = session("preparer", "beta")
    preparer.goto(ORIGIN + "/clients.html")
    pw.expect(preparer.locator("#body")).to_contain_text("This case is empty")
    wages = [statement(name, "W-2 2025 Wages, tips", {
        "f2_01": "000123456", "f2_02": "001234567", "f1_09": pay, "f1_10": "5100"
    }) for name, pay in [("first.pdf", "52000"), ("second.pdf", "52500")]]
    preparer.locator("#files").set_input_files(wages)
    click(preparer, "Store in client vault")
    pw.expect(preparer.locator("#message")).to_contain_text("2 checked")
    preparer.locator("#role").select_option("PREPARED_RETURN")
    preparer.locator("#files").set_input_files(statement(
        "copy.pdf", "2025 1040 Individual Income Tax Return 1a 1z", {"f1_47": "52500", "f2_17": "5100"}
    ))
    click(preparer, "Store in client vault")
    pw.expect(preparer.locator("#message")).to_contain_text("1 checked")
    reviewer = session("reviewer", "beta")
    reviewer.goto(ORIGIN + "/clients.html")
    box = reviewer.get_by_role("region", name="W-2 source comparison")
    pw.expect(box).to_contain_text("+$500.00")
    pw.expect(box).to_contain_text("Unchanged")
    pw.expect(box).to_contain_text("On hold")
    click(reviewer, "Preview #1 only")
    pw.expect(box).to_contain_text("-$500.00 vs. copy")
    click(reviewer, "Preview #2 only")
    pw.expect(box.get_by_text("Matches copy", exact=True)).to_have_count(2)
    click(reviewer, "Reset this pair")
    pw.expect(box).to_contain_text("On hold")
    click(reviewer, "Preview #2 only")
    reviewer.get_by_label("Reason · omit personal details").fill("Verified replacement")
    click(reviewer, "Record 2 changes")
    pw.expect(reviewer.locator("#message")).to_contain_text("Recorded revision 1")
    reviewer.reload()
    pw.expect(box.get_by_text("Matches copy", exact=True)).to_have_count(2)
    pw.expect(box).to_contain_text("Excluded")
    client = session("taxpayer", "beta")
    client.goto(ORIGIN + "/clients.html")
    pw.expect(client.locator("#body")).to_contain_text("second.pdf")
    pw.expect(client.locator(".compare")).to_have_count(0)
    pw.expect(client.locator("body")).not_to_contain_text("Verified replacement")


def test_reviewer_posts_missing_statement_and_verifies_scoped_response(sessions):
    session, _ = sessions
    preparer = session("preparer", "beta")
    preparer.goto(ORIGIN + "/clients.html")
    pw.expect(preparer.locator("#body")).to_contain_text("This case is empty")
    preparer.locator("#role").select_option("PREPARED_RETURN")
    preparer.locator("#files").set_input_files(statement(
        "copy.pdf", "2025 1040 Individual Income Tax Return 1a 1z", {"f1_59": "310"}
    ))
    click(preparer, "Store in client vault")
    pw.expect(preparer.locator(".gap")).to_contain_text("Source missing")
    pw.expect(preparer.locator(".gap button")).to_have_count(0)
    reviewer = session("reviewer", "alpha", "beta")
    reviewer.goto(ORIGIN + "/clients.html#firm")
    reviewer.get_by_label("Filter cases").select_option(label="Evidence gaps")
    pw.expect(reviewer.locator("#firm .casecard")).to_have_count(1)
    pw.expect(reviewer.locator("#firm section h2")).to_have_text("beta")
    click(reviewer, "Open case ↗")
    click(reviewer, "Approve and post 1099-INT request")
    pw.expect(reviewer.locator(".gap")).to_contain_text("Awaiting client")
    client = session("taxpayer", "beta")
    client.goto(ORIGIN + "/portal.html")
    pw.expect(client.locator(".card")).to_contain_text("Bank interest")
    pw.expect(client.locator("body")).not_to_contain_text("$310")
    client.get_by_label("Upload PDF for Bank interest").set_input_files(statement(
        "interest.pdf", "1099-INT", {"CalendarYear2_1": "2025", "f2_9": "310"}
    ))
    pw.expect(client.locator("#msg")).to_contain_text("PDF stored")
    click(client, "Submit for review")
    pw.expect(client.locator(".card")).to_contain_text("In review")
    reviewer.reload()
    pw.expect(reviewer.locator(".gap")).to_contain_text("Awaiting approval")
    reviewer.get_by_role("link", name="Review in document portal").click()
    click(reviewer, "Accept evidence")
    pw.expect(reviewer.locator(".card")).to_contain_text("Accepted")
    reviewer.locator("#back").click()
    pw.expect(reviewer.locator(".gap")).to_contain_text("Resolved")
    click(reviewer, "Firm queue")
    reviewer.get_by_label("Filter cases").select_option(label="Evidence gaps")
    pw.expect(reviewer.locator("#firm")).to_contain_text("No matching clients")


def test_scan_review_with_real_ocr_and_signed_sessions(sessions, monkeypatch):
    from shutil import which
    from taxgram.scan_sample import sample_pdf

    if not all(which(t) for t in ("pdftoppm", "tesseract", "prlimit")):
        pytest.skip("Requires local OCR tools")
    monkeypatch.setenv("TAXGRAM_SCAN_ENABLED", "true")
    session, _ = sessions
    client = session("taxpayer", "beta")
    client.goto(ORIGIN + "/clients.html")
    pw.expect(client.locator("#body")).to_contain_text("This case is empty")
    client.locator("#files").set_input_files(
        dict(name="scan.pdf", mimeType="application/pdf", buffer=sample_pdf())
    )
    click(client, "Store in client vault")
    pw.expect(client.locator("#message")).to_contain_text("1 checked")
    pw.expect(client.locator(".scan")).to_have_count(0)
    preparer = session("preparer", "beta")
    preparer.goto(ORIGIN + "/clients.html")
    click(preparer, "Inspect scan #1")
    pw.expect(preparer.locator(".scan")).to_contain_text("$52,500.00", timeout=12000)
    pw.expect(preparer.locator(".scan input")).to_have_count(0)
    reviewer = session("reviewer", "beta")
    reviewer.goto(ORIGIN + "/clients.html")
    click(reviewer, "Inspect scan #1")
    panel = reviewer.locator(".scan")
    pw.expect(panel.locator(".scanmark")).to_have_count(2, timeout=12000)
    click(reviewer, "Locate box 1")
    pw.expect(panel.locator(".scanmark.chosen")).to_have_count(1)
    save = reviewer.get_by_role("button", name="Record verified amounts")
    pw.expect(save).to_be_disabled()
    for field in panel.get_by_role("checkbox").all():
        field.check()
    pw.expect(save).to_be_enabled()
    reviewer.get_by_label("Reviewed dollars · Box 1").fill("52499.50")
    pw.expect(save).to_be_disabled()
    for field in panel.get_by_role("checkbox").all():
        field.check()
    save.click()
    pw.expect(panel).to_contain_text("Verified reading", timeout=12000)
    reviewer.reload()
    pw.expect(reviewer.locator("#doc1")).to_contain_text("$52,499.50")
    click(reviewer, "Inspect scan #1")
    pw.expect(panel).to_contain_text("Saved reading · $52,499.50", timeout=12000)
    reviewer.once("dialog", lambda dialog: dialog.accept())
    click(reviewer, "Withdraw verification")
    pw.expect(panel).to_contain_text("withdrawn")
    pw.expect(reviewer.locator("#doc1")).not_to_contain_text("$52,499.50")
    client.reload()
    pw.expect(client.locator("#body")).to_contain_text("scan.pdf")
    pw.expect(client.locator(".scan")).to_have_count(0)


def test_separate_accounts_require_explicit_review_and_survive_refresh(sessions):
    session, _ = sessions
    preparer = session("preparer", "beta")
    preparer.goto(ORIGIN + "/clients.html")
    pw.expect(preparer.locator("#body")).to_contain_text("This case is empty")
    files = [statement(f"bank-{n}.pdf", f"1099-INT Account {n}", {
        "CalendarYear2_1": "2025", "f2_9": "120", "f2_2": "000123456", "f2_3": "001234567"
    }) for n in (1, 2)]
    preparer.locator("#files").set_input_files(files)
    click(preparer, "Store in client vault")
    pw.expect(preparer.locator("#message")).to_contain_text("2 checked")
    reviewer = session("reviewer", "beta")
    reviewer.goto(ORIGIN + "/clients.html")
    panel = reviewer.get_by_role("region", name="1099-INT reconciliation")
    pw.expect(panel).to_contain_text("Possible duplicate")
    for n in (1, 2):
        panel.get_by_label(f"Count statement {n}").check()
    pw.expect(panel.get_by_text("Preview selection")).to_be_disabled()
    panel.get_by_label("I verified that the overlapping").check()
    click(reviewer, "Preview selection")
    pw.expect(panel).to_contain_text("$240.00")
    reviewer.get_by_label("Reason · omit personal details").fill("Separate accounts confirmed")
    click(reviewer, "Record 2 changes")
    pw.expect(reviewer.locator("#message")).to_contain_text("Recorded revision 1")
    reviewer.reload()
    pw.expect(panel).to_contain_text("$240.00")
    pw.expect(panel).to_contain_text("Confirmed separate")
    taxpayer = session("taxpayer", "beta")
    taxpayer.goto(ORIGIN + "/clients.html")
    pw.expect(taxpayer.locator("#body")).to_contain_text("bank-2.pdf")
    pw.expect(taxpayer.locator(".recon")).to_have_count(0)
    pw.expect(taxpayer.locator("body")).not_to_contain_text("Separate accounts confirmed")
