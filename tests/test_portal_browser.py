"""Optional Chromium tests of the private workflow with in-process, synthetic identities."""
from datetime import UTC, datetime, timedelta
from io import BytesIO
from pathlib import Path
from os import environ
from unittest.mock import patch
from urllib.parse import urlsplit

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from taxgram.auth_dependencies import require_authenticated_principal
from taxgram.authorization import AuthenticatedPrincipal, TaxGramRole
from taxgram.case_review import router
from taxgram.evidence import FilesystemEvidenceVault
from taxgram.evidence_ingestion import TaxpayerEvidenceIngestion
from taxgram.evidence_persistence import SQLAlchemyEvidenceRepository
from taxgram.persistence import create_engine_from_url, create_schema

pw = pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).resolve().parents[1] / "frontend" / "public"
ORIGIN = "https://taxgram.test"


@pytest.fixture
def sessions(tmp_path):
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
            principal = AuthenticatedPrincipal(
                "synthetic-" + role, "test-firm", frozenset(clients), frozenset({TaxGramRole(role)})
            )
            app.dependency_overrides[require_authenticated_principal] = lambda: principal
            api = TestClient(app)
            page = browser.new_page(viewport={"width": 390 if role == "taxpayer" else 1280,
                                              "height": 850})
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
                res = api.request(req.method, path, content=req.post_data_buffer,
                                  headers={"content-type": req.headers.get("content-type", "")})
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
