"""Persistent, session-scoped audit records and synthetic review PDF exports."""
import hashlib
import io
import json
import os
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from xml.sax.saxutils import escape

from decisions import CATALOG
from engine import Engine, node

router = APIRouter()
CATALOG_BY_ID = {item["id"]: item for item in CATALOG}
COOKIE = "taxgram_review_session"


def now():
    return datetime.now(timezone.utc)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def database(path=None):
    path = path or os.environ.get("TAXGRAM_REVIEW_DB", "/tmp/taxgram-review.sqlite3")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS review_sessions (
      token_hash TEXT PRIMARY KEY, workspace TEXT NOT NULL, actor TEXT NOT NULL,
      identity_kind TEXT NOT NULL, csrf TEXT NOT NULL, expires TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS review_events (
      id TEXT PRIMARY KEY, workspace TEXT NOT NULL, decision_id TEXT NOT NULL,
      option_index INTEGER NOT NULL, rationale TEXT NOT NULL, actor TEXT NOT NULL,
      identity_kind TEXT NOT NULL, created_at TEXT NOT NULL, graph_node TEXT NOT NULL,
      catalog_snapshot TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS review_workspace ON review_events(workspace, created_at);
    CREATE TRIGGER IF NOT EXISTS review_no_update BEFORE UPDATE ON review_events
      BEGIN SELECT RAISE(ABORT, 'immutable review event'); END;
    CREATE TRIGGER IF NOT EXISTS review_no_delete BEFORE DELETE ON review_events
      BEGIN SELECT RAISE(ABORT, 'immutable review event'); END;
    """)
    return db


def session(request):
    token = request.cookies.get(COOKIE, "")
    if not token:
        raise HTTPException(401, "Start a review session first")
    with database() as db:
        row = db.execute("SELECT * FROM review_sessions WHERE token_hash=?", (digest(token),)).fetchone()
    if not row or datetime.fromisoformat(row["expires"]) <= now():
        raise HTTPException(401, "Review session expired")
    return dict(row)


def require_csrf(request, current):
    supplied = request.headers.get("x-review-csrf", "")
    if not secrets.compare_digest(supplied, current["csrf"]):
        raise HTTPException(403, "Invalid review request")
    origin = request.headers.get("origin")
    if origin and origin.rstrip("/") != str(request.base_url).rstrip("/"):
        raise HTTPException(403, "Cross-origin review request rejected")


class Login(BaseModel):
    token: str = Field(default="", max_length=512)


@router.post("/review/session")
def start_session(body: Login, request: Request, response: Response):
    origin = request.headers.get("origin")
    if origin and origin.rstrip("/") != str(request.base_url).rstrip("/"):
        raise HTTPException(403, "Cross-origin review request rejected")
    # A supplied token explicitly switches the session identity.
    try:
        current = session(request)
        if not body.token:
            return {k: current[k] for k in ("actor", "identity_kind", "csrf")}
    except HTTPException:
        pass
    try:
        reviewers = json.loads(os.environ.get("TAXGRAM_REVIEWERS", "{}"))
        if not isinstance(reviewers, dict): raise ValueError()
    except (ValueError, TypeError):
        raise HTTPException(503, "Reviewer authentication is unavailable")
    if body.token:
        actor = next((name for token, name in reviewers.items()
                      if isinstance(token, str) and isinstance(name, str) and name.strip()
                      and secrets.compare_digest(token, body.token)), None)
        if not actor: raise HTTPException(401, "Invalid reviewer token")
        workspace, kind = "research", "authenticated reviewer"
    else:
        if os.environ.get("TAXGRAM_DEMO_SESSIONS", "true").lower() != "true":
            raise HTTPException(401, "Reviewer token required")
        workspace = "demo-" + secrets.token_hex(16)
        actor, kind = "Demo reviewer " + workspace[-8:], "demo session"
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    expires = (now() + timedelta(days=7)).isoformat()
    with database() as db:
        db.execute("INSERT INTO review_sessions VALUES (?,?,?,?,?,?)",
                   (digest(token), workspace, actor, kind, csrf, expires))
    response.set_cookie(COOKIE, token, httponly=True, secure=request.url.scheme == "https",
                        samesite="strict", max_age=604800, path="/")
    response.headers["Cache-Control"] = "no-store"
    return {"actor": actor, "identity_kind": kind, "csrf": csrf}


class DecisionInput(BaseModel):
    decision_id: str = Field(max_length=80)
    option_index: int = Field(ge=0, le=100)
    rationale: str = Field(min_length=1, max_length=1000)


def event_dict(row):
    result = dict(row)
    result.pop("workspace", None)
    result["catalog"] = json.loads(result.pop("catalog_snapshot"))
    return result


@router.get("/review/session")
def current_session(request: Request, response: Response):
    current = session(request)
    response.headers["Cache-Control"] = "no-store"
    return {k: current[k] for k in ("actor", "identity_kind", "csrf")}


@router.post("/review/decisions")
def record_decision(body: DecisionInput, request: Request):
    current = session(request)
    require_csrf(request, current)
    item = CATALOG_BY_ID.get(body.decision_id)
    if not item or body.option_index >= len(item["options"]) or not body.rationale.strip():
        raise HTTPException(400, "Choose a valid option and provide a reason")
    anchor = str(node(item["anchors"][0]))
    ident, timestamp = secrets.token_hex(16), now().isoformat()
    snapshot = json.dumps({"title": item["title"], "question": item["question"],
                           "options": item["options"], "source": item["source"]})
    with database() as db:
        db.execute("INSERT INTO review_events VALUES (?,?,?,?,?,?,?,?,?,?)",
                   (ident, current["workspace"], body.decision_id, body.option_index,
                    body.rationale.strip(), current["actor"], current["identity_kind"],
                    timestamp, anchor, snapshot))
        row = db.execute("SELECT * FROM review_events WHERE id=?", (ident,)).fetchone()
    return event_dict(row)


@router.get("/review/decisions")
def decision_history(request: Request, response: Response):
    current = session(request)
    response.headers["Cache-Control"] = "no-store"
    with database() as db:
        rows = db.execute("SELECT * FROM review_events WHERE workspace=? ORDER BY created_at, rowid",
                          (current["workspace"],)).fetchall()
    return {"actor": current["actor"], "identity_kind": current["identity_kind"],
            "events": [event_dict(row) for row in rows]}


def money(cents):
    return f"${cents / 100:,.2f}"


def make_pdf(dataset, facts, events, public_url):
    """Render only values computed from the fixed synthetic case."""
    from urllib.parse import unquote
    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=letter, title="TaxGram synthetic review return",
                            author="TaxGram", leftMargin=42, rightMargin=42)
    styles = getSampleStyleSheet()
    story = []
    def paragraph(value, style="BodyText"):
        story.append(Paragraph(escape(str(value)), styles[style]))
    paragraph("TaxGram | 2025 MFJ review copy", "Title")
    paragraph("SYNTHETIC RESEARCH DRAFT — not an official filing-ready return.")
    paragraph("Generated " + now().isoformat())
    story.append(Spacer(1, 12))
    paragraph("Official 2025 form layouts follow the decision history. Only the fixed synthetic scenario is populated. Identity fields and unsupported entries are blank.")
    paragraph("Decision history", "Heading1")
    paragraph("Recorded review choices are advisory and do not change the synthetic calculations.")
    if not events: paragraph("No decisions recorded.")
    for event in events:
        item = event["catalog"]
        paragraph(item["title"], "Heading2")
        paragraph("Selected: " + item["options"][event["option_index"]]["label"])
        paragraph("Implication: " + item["options"][event["option_index"]]["implication"])
        paragraph("By " + event["actor"] + " (" + event["identity_kind"] + ") · " + event["created_at"])
        paragraph("Reason: " + event["rationale"])
        paragraph("Alternatives: " + "; ".join(o["label"] for o in item["options"]))
        url = public_url.rstrip("/") + "/#case?" + urlencode({"node": event["graph_node"], "decision": event["id"]})
        story.append(Paragraph('<link href="' + escape(url, {'"': '&quot;'}) + '" color="#00675e">Open decision in graph</link>', styles["BodyText"]))
        story.append(Spacer(1, 8))
    doc.build(story)
    out.seek(0)
    from pypdf import PdfReader, PdfWriter
    from form_pdf import append_forms
    writer = PdfWriter()
    for page in PdfReader(out).pages:
        writer.add_page(page)
    append_forms(writer, facts)
    final = io.BytesIO()
    writer.write(final)
    final.seek(0)
    return final


def register(app, dataset, facts):
    app.include_router(router)
    @app.get("/review/publish.pdf")
    def publish(request: Request):
        current = session(request)
        with database() as db:
            rows = db.execute("SELECT * FROM review_events WHERE workspace=? ORDER BY created_at, rowid",
                              (current["workspace"],)).fetchall()
        url = os.environ.get("TAXGRAM_PUBLIC_URL", str(request.base_url)).rstrip("/")
        if not url.startswith(("https://", "http://")):
            raise HTTPException(503, "Public URL is not configured")
        pdf = make_pdf(dataset, facts, [event_dict(row) for row in rows], url)
        return StreamingResponse(pdf, media_type="application/pdf", headers={
            "Content-Disposition": 'attachment; filename="TaxGram-2025-Review.pdf"',
            "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})
