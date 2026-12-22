import io
import sqlite3
import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader
from api import app, d, SYNTHETIC
from form_pdf import synthetic_return
from publish_review import database, make_pdf


@pytest.fixture
def clients(tmp_path, monkeypatch):
    monkeypatch.setenv("TAXGRAM_REVIEW_DB", str(tmp_path / "audit.sqlite"))
    monkeypatch.setenv("TAXGRAM_REVIEWERS", '{"test-secret":"Reviewer A"}')
    return TestClient(app), TestClient(app)


def login(client, token=""):
    response = client.post("/review/session", json={"token": token})
    assert response.status_code == 200
    return response.json()


def record(client, session, **overrides):
    body = {"decision_id": "rental-basis", "option_index": 1, "rationale": "Synthetic evidence reviewed"}
    body.update(overrides)
    return client.post("/review/decisions", json=body, headers={"X-Review-CSRF": session["csrf"]})


def test_persistent_history_identity_and_graph(clients):
    first, other = clients
    session = login(first)
    assert session["identity_kind"] == "demo session"
    assert first.post("/review/decisions", json={}).status_code == 422
    assert first.post("/review/decisions", json={"decision_id":"rental-basis","option_index":0,"rationale":"test"}).status_code == 403
    assert record(first, session, option_index=99).status_code == 400
    saved = record(first, session)
    assert saved.status_code == 200
    event = saved.json()
    assert event["actor"] == session["actor"] and event["created_at"].endswith("+00:00")
    assert event["graph_node"].startswith("https://taxgram.example/")
    assert event["catalog"]["options"][1]["label"]
    assert first.get("/review/decisions").json()["events"][0]["id"] == event["id"]
    login(other)
    assert other.get("/review/decisions").json()["events"] == []
    with database() as db:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("DELETE FROM review_events WHERE id=?", (event["id"],))
    response = first.get("/review/publish.pdf")
    assert response.status_code == 200 and response.headers["content-type"] == "application/pdf"
    pdf = PdfReader(io.BytesIO(response.content))
    text = "\n".join(p.extract_text() for p in pdf.pages)
    assert session["actor"] in text and "Synthetic evidence reviewed" in text
    assert "Open decision in graph" in text and "NOT FOR FILING" in text
    assert any(p.get("/Annots") for p in pdf.pages)  # Graph link in the audit report.


def test_authenticated_shared_workspace_and_origin(clients):
    a, b = clients
    assert a.post("/review/session", json={"token":"wrong"}).status_code == 401
    sa, sb = login(a, "test-secret"), login(b, "test-secret")
    assert sa["identity_kind"] == "authenticated reviewer"
    assert record(a, sa).status_code == 200
    assert len(b.get("/review/decisions").json()["events"]) == 1
    assert a.post("/review/decisions", json={"decision_id":"rental-basis","option_index":0,"rationale":"x"},
                  headers={"X-Review-CSRF":sa["csrf"],"Origin":"https://evil.example"}).status_code == 403


def test_synthetic_return_and_pdf():
    result = synthetic_return(SYNTHETIC)
    assert result["fields_cents"]["24"] > 0 and result["filing_ready"] is False
    pdf = PdfReader(make_pdf(d, SYNTHETIC, [], "https://example.com"))
    assert len(pdf.pages) >= 12
    text = "\n".join(p.extract_text() for p in pdf.pages)
    assert "Synthetic covered sale" in text
    assert "SYNTHETIC RESEARCH DRAFT" in text
