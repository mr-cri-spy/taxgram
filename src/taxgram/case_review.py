"""Authenticated, scoped evidence review. Calculations here are never filing approvals."""
from datetime import UTC
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from .auth_dependencies import require_authenticated_principal
from .authorization import AuthenticatedPrincipal, TaxGramRole, require_taxpayer_scope
from .evidence import EvidenceDocument, EvidenceStatus, _safe_identity
from .evidence_api import EvidenceUploadUnavailable, get_evidence_ingestion
from .persistence import evidence_documents as documents
from .private_case import extract, preview
from .review_ledger import journal
from .investigation import Scenario, catalog, investigate
from .answers import answer_book
from .operations import summarize
from .assignments import Update, assignment

router = APIRouter(prefix="/v1/private")
STAFF = {TaxGramRole.PREPARER, TaxGramRole.REVIEWER}


class Preview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decisions: dict[str, Literal["include", "exclude", "pending"]] = Field(default_factory=dict, max_length=100)


class SaveReview(Preview):
    revision: int = Field(ge=0, strict=True)
    snapshot: str = Field(pattern="^[a-f0-9]{64}$")
    reason: str = Field(min_length=1, max_length=500)


def access(response: Response, principal: AuthenticatedPrincipal = Depends(require_authenticated_principal)):
    response.headers["Cache-Control"] = "private, no-store"
    if not principal.roles.intersection(STAFF | {TaxGramRole.TAXPAYER}):
        raise HTTPException(403, "Client access required")
    try:
        valid = _safe_identity(principal.tenant_id, "tenant") == principal.tenant_id
    except ValueError:
        valid = False
    if not valid:
        raise HTTPException(403, "Invalid firm")
    return principal


@router.get("/clients")
def clients(principal: AuthenticatedPrincipal = Depends(access)):
    return dict(clients=sorted(principal.taxpayer_ids), review=bool(STAFF & principal.roles),
                upload=bool({TaxGramRole.PREPARER, TaxGramRole.TAXPAYER} & principal.roles),
                reference=TaxGramRole.PREPARER in principal.roles)


def read_case(service, tenant, client, staff):
    query = select(documents).where(
        documents.c.tenant_id == tenant, documents.c.taxpayer_id == client,
        documents.c.tax_year == 2025)
    if not staff:
        query = query.where(documents.c.document_type != "PREPARED_RETURN")
    with service.repository.engine.connect() as connection:
        rows = connection.execute(query.order_by(documents.c.received_at,
                                                  documents.c.evidence_id).limit(101)).mappings().all()
    if len(rows) > 100 or sum(r["size_bytes"] for r in rows) > 100_000_000:
        raise HTTPException(413, "Case exceeds pilot review limit")
    records = {}
    for row in rows:
        fields = dict(row)
        if fields["received_at"].tzinfo is None:
            fields["received_at"] = fields["received_at"].replace(tzinfo=UTC)
        fields["status"] = EvidenceStatus(fields["status"])
        doc = EvidenceDocument(**fields)
        role = "reference" if doc.document_type == "PREPARED_RETURN" else "input"
        if doc.sha256 in records:
            if records[doc.sha256]["role"] != role:
                raise HTTPException(409, "A PDF appears on both sides. Review classifications.")
            continue
        item = dict(revision=len(records)+1, digest=doc.sha256, role=role,
                    recorded_at=doc.received_at.isoformat(), filename=doc.original_filename,
                    form=doc.document_type, facts={})
        if staff:
            blob = service.vault.read_pdf(doc, tenant, client)
            try:
                item.update(extract(blob, role))
            except Exception:
                item.update(form="Manual review", review=True)
        records[doc.sha256] = item
    return records


@router.post("/clients/{client}/2025")
def review(client: str, body: Preview, principal: AuthenticatedPrincipal = Depends(access)):
    return build_review(client, body, principal)


@router.post("/clients/{client}/2025/decisions")
def save_review(client: str, body: SaveReview, principal: AuthenticatedPrincipal = Depends(access)):
    if TaxGramRole.REVIEWER not in principal.roles:
        raise HTTPException(403, "Reviewer role required to record decisions")
    return build_review(client, body, principal, True)


def build_review(client, body, principal, saving=False):
    try:
        require_taxpayer_scope(principal, principal.tenant_id, client)
        if _safe_identity(client, "client") != client:
            raise PermissionError
    except (PermissionError, ValueError) as exc:
        raise HTTPException(403, "Client access denied") from exc
    staff = bool(STAFF & principal.roles)
    if body.decisions and not staff:
        raise HTTPException(403, "Reviewer role required")
    try:
        service = get_evidence_ingestion()
        records = read_case(service, principal.tenant_id, client, staff)
        if staff:
            ledger = journal(service.repository.engine, principal, client, records, body if saving else None)
            ledger["can_save"] = ledger["enabled"] and TaxGramRole.REVIEWER in principal.roles
    except (EvidenceUploadUnavailable, SQLAlchemyError, OSError, PermissionError, ValueError) as exc:
        raise HTTPException(503, "Private evidence unavailable") from exc
    if not staff:
        return dict(case=client, year=2025, documents=[
            {k: d[k] for k in ("revision", "form", "filename", "recorded_at")}
            for d in records.values()])
    if body.decisions.keys() - records.keys():
        raise HTTPException(409, "Document selection is stale")
    from .atlas import review_graph
    selected = {key:value for key,value in ledger["selections"].items() if key in records}
    report = preview(client, records, {**selected, **body.decisions})
    report["ledger"] = ledger
    report["graph"] = review_graph(report)
    report["lab"] = catalog(report)
    report["answers"] = answer_book(report)
    return report


class Investigation(Preview):
    scenario: Scenario


@router.post("/clients/{client}/2025/investigate")
def private_impact(client: str, body: Investigation, principal: AuthenticatedPrincipal = Depends(access)):
    if not STAFF & principal.roles:
        raise HTTPException(403,"Staff access required")
    return investigate(build_review(client,body,principal),body.scenario)


@router.post("/clients/{client}/2025/work")
def case_work(client: str, body: Update | None = None, principal: AuthenticatedPrincipal = Depends(access)):
    reviewer = TaxGramRole.REVIEWER in principal.roles
    if not STAFF & principal.roles or (body and not reviewer):
        raise HTTPException(403,"Staff access required")
    report = build_review(client,Preview(),principal)
    try:
        engine = get_evidence_ingestion().repository.engine
        work = assignment(engine,principal,report,reviewer,body)
    except (EvidenceUploadUnavailable, SQLAlchemyError) as exc:
        raise HTTPException(503,"Case work unavailable") from exc
    return dict(**summarize(report),work=work)
