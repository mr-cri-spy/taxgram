"""Authenticated, scoped evidence review. Calculations here are never filing approvals."""
from datetime import UTC
from hashlib import sha256
from threading import Lock
from pypdf.errors import PdfReadError
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response, File, Form, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from .auth_dependencies import require_authenticated_principal
from .authorization import AuthenticatedPrincipal, TaxGramRole, require_taxpayer_scope
from .evidence import EvidenceDocument, EvidenceStatus, _safe_identity
from .evidence_api import EvidenceUploadUnavailable, get_evidence_ingestion
from .persistence import evidence_documents as documents
from .private_case import extract, preview
from .intake import LINES
from .review_ledger import journal
from .investigation import Scenario, catalog, investigate
from .answers import answer_book
from .operations import summarize, evidence_gaps
from .portal import Change, counts, inputs, portal_data, gap_requests
from .assignments import Update, assignment
from .scan import recognize, ScanUnavailable
from .scan_review import ScanAction, apply_reviews, record

router = APIRouter(prefix="/v1/private")
STAFF = {TaxGramRole.PREPARER, TaxGramRole.REVIEWER}
intake_locks = [Lock() for _ in range(32)]


class Preview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decisions: dict[str, Literal["include", "exclude", "pending", "distinct"]] = Field(default_factory=dict, max_length=100)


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
    groups = {}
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
                def related(pair):
                    prior=groups.setdefault(pair,[])
                    result=prior.copy()
                    prior.append(item["revision"])
                    return result
                item.update(extract(blob, role, group=related))
            except Exception:
                item.update(form="Manual review", review=True)
            if (role == "input" and doc.status == EvidenceStatus.NEEDS_OCR
                    and item.get("pages") == 1 and not item["facts"]):
                item["scan"] = dict(revision=0, decision="pending", enabled=False)
        records[doc.sha256] = item
    if staff:
        apply_reviews(service.repository.engine, tenant, client, records)
    return records


@router.post("/clients/{client}/2025")
def review(client: str, body: Preview, principal: AuthenticatedPrincipal = Depends(access)):
    return build_review(client, body, principal)


@router.post("/clients/{client}/2025/decisions")
def save_review(client: str, body: SaveReview, principal: AuthenticatedPrincipal = Depends(access)):
    if TaxGramRole.REVIEWER not in principal.roles:
        raise HTTPException(403, "Reviewer role required to record decisions")
    with intake_locks[hash((principal.tenant_id, client)) % len(intake_locks)]:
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
            for key, choice in body.decisions.items():
                if key not in records:
                    raise HTTPException(409, "Document selection is stale")
                doc = records[key]
                if choice == "distinct" and (doc["role"] != "input" or doc["form"] not in LINES
                                             or not doc["facts"]):
                    raise HTTPException(422, "Select a mapped input to confirm separate sources")
            ledger = journal(service.repository.engine, principal, client, records, body if saving else None)
            ledger["can_save"] = ledger["enabled"] and TaxGramRole.REVIEWER in principal.roles
    except (EvidenceUploadUnavailable, SQLAlchemyError, OSError, PermissionError, ValueError) as exc:
        raise HTTPException(503, "Private evidence unavailable") from exc
    if not staff:
        return dict(case=client, year=2025, documents=[
            {k: d[k] for k in ("revision", "form", "filename", "recorded_at")}
            for d in records.values()])
    from .atlas import review_graph
    selected = {key:value for key,value in ledger["selections"].items() if key in records}
    report = preview(client, records, {**selected, **body.decisions})
    try:
        requests = gap_requests(service.repository.engine, principal, client, report["documents"])
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Request history unavailable") from exc
    report["gaps"] = evidence_gaps(report, requests or {})
    draft = bool(body.decisions) and not saving
    if draft:
        for gap in report["gaps"]:
            if gap["status"] == "resolved":
                gap["status"] = "preview"
    report["can_request"] = (requests is not None and not draft
                             and TaxGramRole.REVIEWER in principal.roles)
    report["scan_reviewer"] = TaxGramRole.REVIEWER in principal.roles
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
        progress = counts(engine,principal,client)
        work = assignment(engine,principal,report,reviewer,body)
    except (EvidenceUploadUnavailable, SQLAlchemyError) as exc:
        raise HTTPException(503,"Case work unavailable") from exc
    return dict(**summarize(report),work=work,portal=progress)


@router.post("/clients/{client}/2025/intake")
def receive(client: str, file: UploadFile = File(...), role: Literal["input","reference"] = Form(...),
            principal: AuthenticatedPrincipal = Depends(access)):
    if not principal.roles.intersection({TaxGramRole.PREPARER,TaxGramRole.TAXPAYER}):
        raise HTTPException(403,"Uploader role required")
    if role=="reference" and TaxGramRole.PREPARER not in principal.roles:
        raise HTTPException(403,"Preparer role required")
    try:
        require_taxpayer_scope(principal,principal.tenant_id,client)
        if _safe_identity(client,"client")!=client:
            raise PermissionError
    except (PermissionError,ValueError) as exc:
        raise HTTPException(403,"Client access denied") from exc
    blob=file.file.read(20*1024*1024+1)
    if len(blob)>20*1024*1024:
        raise HTTPException(413,"File too large")
    if not blob.startswith(b"%PDF-"):
        raise HTTPException(400,"Unreadable PDF")
    digest=sha256(blob).hexdigest()
    tenant=principal.tenant_id
    try:
        service=get_evidence_ingestion()
        with intake_locks[hash((tenant,client))%len(intake_locks)]:
            query=select(documents.c.sha256,documents.c.document_type,documents.c.size_bytes,documents.c.evidence_id).where(
                documents.c.tenant_id==tenant,documents.c.taxpayer_id==client,documents.c.tax_year==2025)
            with service.repository.engine.connect() as conn:
                rows=conn.execute(query.limit(101)).all()
            same=[r for r in rows if r.sha256==digest]
            if any((r.document_type=="PREPARED_RETURN")!=(role=="reference") for r in same):
                raise HTTPException(409,"Check document role")
            if same:
                return dict(status="duplicate",form=None,attachment=same[0].evidence_id)
            if len(rows)>=100 or sum(r.size_bytes for r in rows)+len(blob)>100_000_000:
                raise HTTPException(413,"Case capacity reached")
            try:
                parsed=extract(blob,role)
            except Exception as exc:
                raise HTTPException(400,"Unreadable PDF") from exc
            kind=parsed["form"]
            typed={"W-2":"W2","1099-INT":"1099_INT","1099-DIV":"1099_DIV",
                   "FORM 1099-B":"1099_B","FORM 1098":"1098","SCHEDULE K-1":"K1"}
            label="PREPARED_RETURN" if role=="reference" else typed.get(kind,"OTHER")
            result=service.ingest_pdf(tenant,client,2025,label,file.filename or "upload.pdf",blob)
        mapped=any(parsed.get(k) for k in ("facts","path","observations","checklist"))
        status="correction" if parsed.get("correction") else "mapped" if mapped else "manual"
        return dict(status=status,form=kind,attachment=result.document.evidence_id,
                    scan_required=result.document.status == EvidenceStatus.NEEDS_OCR)
    except (ValueError,PdfReadError) as exc:
        raise HTTPException(400,"Unsupported file") from exc
    except (SQLAlchemyError,EvidenceUploadUnavailable,OSError) as exc:
        raise HTTPException(503,"Storage unavailable") from exc


def portal_service(principal,client):
    try:
        require_taxpayer_scope(principal,principal.tenant_id,client)
        if _safe_identity(client,"client")!=client:
            raise PermissionError
        return get_evidence_ingestion()
    except (PermissionError,ValueError) as exc:
        raise HTTPException(403,"Access denied") from exc
    except EvidenceUploadUnavailable as exc:
        raise HTTPException(503,"Storage unavailable") from exc


@router.post("/clients/{client}/2025/portal")
def portal(client: str, body: Change | None = None, principal: AuthenticatedPrincipal = Depends(access)):
    service=portal_service(principal,client)
    try:
        return portal_data(service.repository.engine,principal,client,body)
    except SQLAlchemyError as exc:
        raise HTTPException(503,"Storage unavailable") from exc


class ViewInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    evidence: str = Field(pattern=r"^[a-f0-9]{64}$")


@router.post("/clients/{client}/2025/portal/file")
def portal_file(client: str, body: ViewInput, principal: AuthenticatedPrincipal = Depends(access)):
    if not STAFF & principal.roles:
        raise HTTPException(403,"Staff required")
    service=portal_service(principal,client)
    try:
        with service.repository.engine.connect() as conn:
            row=conn.execute(inputs(principal,client).where(
                documents.c.evidence_id==body.evidence)).mappings().one_or_none()
        if row is None:
            raise HTTPException(404,"Input unavailable")
        fields=dict(row)
        if fields["received_at"].tzinfo is None:
            fields["received_at"]=fields["received_at"].replace(tzinfo=UTC)
        fields["status"]=EvidenceStatus(fields["status"])
        blob=service.vault.read_pdf(EvidenceDocument(**fields),principal.tenant_id,client)
    except (SQLAlchemyError,OSError,PermissionError,ValueError) as exc:
        raise HTTPException(503,"Input unavailable") from exc
    return Response(blob,media_type="application/pdf",headers={"Cache-Control":"private, no-store",
        "Content-Disposition":'attachment; filename="evidence.pdf"',"X-Content-Type-Options":"nosniff"})


class GapApproval(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    topic: Literal["wages", "interest", "dividends"]
    snapshot: str = Field(pattern=r"^[a-f0-9]{64}$")
    revision: int = Field(ge=0)


@router.post("/clients/{client}/2025/gap-request")
def approve_gap(client: str, body: GapApproval,
                principal: AuthenticatedPrincipal = Depends(access)):
    if TaxGramRole.REVIEWER not in principal.roles:
        raise HTTPException(403, "Reviewer approval required")
    # Serialize with case uploads and reviewer decisions in this pilot process.
    with intake_locks[hash((principal.tenant_id, client)) % len(intake_locks)]:
        report = build_review(client, Preview(), principal)
        if not report["can_request"]:
            raise HTTPException(503, "Request history unavailable")
        ledger = report["ledger"]
        if (ledger["revision"] != body.revision or ledger["snapshot"] != body.snapshot or
                not any(g["topic"] == body.topic and g["status"] == "missing" for g in report["gaps"])):
            raise HTTPException(409, "Evidence or request changed. Refresh the review.")
        # The existing portal enforces scope and rejects duplicate topic/revision pairs.
        portal(client, Change(topic=body.topic, revision=0, action="request"), principal)
        return {"status": "requested", "topic": body.topic}


@router.post("/clients/{client}/2025/scan")
def scan_document(client: str, body: ScanAction,
                  principal: AuthenticatedPrincipal = Depends(access)):
    if not STAFF & principal.roles or (body.action != "inspect" and
                                       TaxGramRole.REVIEWER not in principal.roles):
        raise HTTPException(403, "Staff inspection or reviewer decision required")
    service = portal_service(principal, client)
    with intake_locks[hash((principal.tenant_id, client)) % len(intake_locks)]:
        try:
            engine = service.repository.engine
            records = read_case(service, principal.tenant_id, client, True)
            item = records.get(body.digest, {})
            state = item.get("scan")
            if not state:
                raise HTTPException(404, "Scanned input unavailable")
            if not state["enabled"]:
                raise HTTPException(503, "Scan review is disabled")
            ledger = journal(engine, principal, client, records)
            if (state["revision"] != body.revision or body.snapshot != ledger["snapshot"]
                    or body.ledger_revision != ledger["revision"]):
                raise HTTPException(409, "Review changed. Reload this case.")
            result = None
            if body.action == "withdraw":
                if state["decision"] != "verified":
                    raise HTTPException(409, "No verified reading")
            else:
                if ledger["selections"].get(body.digest) == "exclude" and body.action == "verify":
                    raise HTTPException(409, "Input is excluded")
                with engine.connect() as conn:
                    key = conn.execute(inputs(principal, client).where(
                        documents.c.sha256 == body.digest)).mappings().first()
                if not key:
                    raise HTTPException(404, "Input unavailable")
                pdf = portal_file(client, ViewInput(evidence=key["evidence_id"]), principal).body
                result = recognize(pdf)
                if body.action == "inspect":
                    return result
            record(engine, principal, client, body, result)
            return {"revision": body.revision + 1}
        except (ScanUnavailable, SQLAlchemyError, EvidenceUploadUnavailable, ValueError,
                OSError, PermissionError) as exc:
            raise HTTPException(503, "Scan unavailable. Review the original manually.") from exc
