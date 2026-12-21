"""Private evidence requests. Each transition is a new, case-scoped record."""
from datetime import UTC, datetime, timedelta
import os
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import JSON, Column, Integer, String, Table, insert, inspect, select
from sqlalchemy.exc import IntegrityError

from .authorization import TaxGramRole
from .operations import SOURCE_TOPICS
from .persistence import create_engine_from_url, evidence_documents, metadata

TOPICS = {
    **SOURCE_TOPICS,
    "trades": ("Broker confirmations", "Include purchase and sale dates, proceeds and cost basis."),
    "rental": ("Rental activity", "Include partnership K-1s and available prior loss and basis records."),
    "gifts": ("Donation receipts", "Include dated acknowledgments and any annual statements."),
    "property": ("Property tax receipts", "Include the payment date and amount paid."),
    "mortgage": ("Mortgage interest", "Include Form 1098 for each lender."),
}
REASONS = ["Include all pages", "Use the requested tax year", "Upload a legible copy",
           "Provide the corrected statement", "Supply the requested document type"]
events = Table("taxgram_portal_events", metadata,
    Column("firm",String(128),primary_key=True),Column("client",String(128),primary_key=True),
    Column("year",Integer,primary_key=True),Column("topic",String(32),primary_key=True),
    Column("revision",Integer,primary_key=True),Column("actor",String(256),nullable=False),
    Column("state",String(24),nullable=False),Column("recorded",String(40),nullable=False),
    Column("reason",String(128)),Column("files",JSON,nullable=False))


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid",strict=True)
    topic: str = Field(max_length=32)
    revision: int = Field(ge=0)
    action: Literal["request","submit","accept","return","reopen","remind"]
    files: list[str] = Field(default_factory=list,max_length=100)
    reason: str | None = Field(default=None,max_length=128)


def scope(principal,client):
    return dict(firm=principal.tenant_id,client=client,year=2025)


def inputs(principal,client):
    t=evidence_documents.c
    return select(evidence_documents).where(t.tenant_id==principal.tenant_id,
        t.taxpayer_id==client,t.tax_year==2025,t.document_type!="PREPARED_RETURN")


REMINDER_INTERVAL = timedelta(days=7)
OPEN = {"Requested", "Correction"}


def reminder_due(row, now):
    return (row["state"] in OPEN and
            now - datetime.fromisoformat(row["recorded"]) >= REMINDER_INTERVAL)


def latest(conn,principal,client,history=None):
    query=select(events).filter_by(**scope(principal,client)).order_by(events.c.revision)
    records = {}
    for item in conn.execute(query).mappings():
        row = dict(item)
        previous = records.get(row["topic"], {})
        # Only reminder approval can repeat an open state in consecutive revisions.
        reminder = row["state"] in OPEN and previous.get("state") == row["state"]
        row["since"] = previous["since"] if reminder else row["recorded"]
        row["reminded"] = reminder
        records[row["topic"]] = row
        if history is not None:
            history.append(dict(topic=row["topic"], revision=row["revision"],
                                action="Reminder posted" if reminder else row["state"],
                                actor=row["actor"], recorded=row["recorded"],
                                reason=row["reason"], file_count=len(row["files"])))
    return records


def counts(engine,principal,client):
    if not inspect(engine).has_table(events.name):
        return None
    with engine.connect() as conn:
        rows = latest(conn,principal,client).values()
        now = datetime.now(UTC)
        return dict(**queue_summary(rows, now), reminders_due=sum(reminder_due(r, now) for r in rows))


def queue_summary(requests, now):
    """Measure the latest revision per topic, without exposing files or actors."""
    waiting, submitted = [], []
    accepted = 0
    for row in requests:
        if row["state"] == "Accepted":
            accepted += 1
            continue
        age = max(0, (now - datetime.fromisoformat(row.get("since", row["recorded"]))).days)
        if row["state"] in ("Requested", "Correction"):
            waiting.append(age)
        elif row["state"] == "Submitted":
            submitted.append(age)
    return dict(waiting=len(waiting), submitted=len(submitted), accepted=accepted,
                client_days=max(waiting, default=None), review_days=max(submitted, default=None))


def portal_data(engine,principal,client,change=None):
    staff=bool(principal.roles & {TaxGramRole.PREPARER,TaxGramRole.REVIEWER})
    reviewer=TaxGramRole.REVIEWER in principal.roles
    if not inspect(engine).has_table(events.name):
        raise HTTPException(503,"Portal storage not initialized")
    with engine.begin() as conn:
        history = [] if staff else None
        records=latest(conn,principal,client,history)
        now = datetime.now(UTC)
        documents={r["evidence_id"]:r["original_filename"] for r in conn.execute(
            inputs(principal,client).order_by(evidence_documents.c.received_at)).mappings()}
        if change:
            action=change.action
            if (action=="submit" and (staff or TaxGramRole.TAXPAYER not in principal.roles)
                    or action!="submit" and not reviewer):
                raise HTTPException(403,"Action unavailable for this role")
            if change.topic not in TOPICS:
                raise HTTPException(422,"Unknown request type")
            old=records.get(change.topic,{})
            if old.get("revision",0)!=change.revision:
                raise HTTPException(409,"Request changed")
            target={("request",None):"Requested",("submit","Requested"):"Submitted",
                    ("submit","Correction"):"Submitted",("accept","Submitted"):"Accepted",
                    ("return","Submitted"):"Correction",("reopen","Accepted"):"Correction"}
            state=target.get((action,old.get("state")))
            reason = change.reason
            if action == "remind":
                if reason is not None:
                    raise HTTPException(422,"Reminder text is fixed")
                if not old or not reminder_due(old, now):
                    raise HTTPException(409,"Reminder is not due")
                state, reason = old["state"], old["reason"]
            if not state:
                raise HTTPException(409,"Refresh request status")
            if (state=="Correction" and reason not in REASONS or
                    state!="Correction" and reason is not None):
                raise HTTPException(422,"Invalid correction reason")
            files=old.get("files",[])
            if action=="submit":
                files=change.files
                if not files or len(files)!=len(set(files)) or not set(files)<=documents.keys():
                    raise HTTPException(422,"Select valid client evidence")
            elif change.files:
                raise HTTPException(422,"Only the client can submit files")
            if action=="accept" and not set(files)<=documents.keys():
                raise HTTPException(409,"Evidence unavailable")
            event=dict(**scope(principal,client),topic=change.topic,revision=change.revision+1,
                       state=state,files=files,reason=reason,actor=principal.subject_id,
                       recorded=now.isoformat())
            try:
                conn.execute(insert(events).values(**event))
            except IntegrityError as exc:
                raise HTTPException(409,"Request changed") from exc
            history = [] if staff else None
            records = latest(conn,principal,client,history)
        public=[{key:r[key] for key in ("topic","state","revision","reason","files","recorded","reminded","since")}
                for r in records.values()]
        if reviewer:
            for row in public:
                row["reminder_due"] = reminder_due(row, now)
        allowed=set(TOPICS) if staff else set(records)
        return dict(staff=staff,reviewer=reviewer,requests=public,
                    history=sorted(history or [], key=lambda e:e["recorded"], reverse=True),
                    topics={k:v for k,v in TOPICS.items() if k in allowed},
                    reasons=REASONS if reviewer else [],documents=documents)


def gap_requests(engine, principal, client, documents):
    """Join portal file IDs to case-local review numbers without exposing file IDs."""
    if not inspect(engine).has_table(events.name):
        return None
    with engine.connect() as conn:
        rows = latest(conn, principal, client)
        if not rows:
            return {}
        numbers = {d["digest"]: d["revision"] for d in documents if d["role"] == "input"}
        refs = {r.evidence_id: numbers.get(r.sha256) for r in conn.execute(inputs(principal, client))}
        result = {}
        for topic, row in rows.items():
            mapped = [refs.get(key) for key in row["files"]]
            result[topic] = dict(state=row["state"], documents=[n for n in mapped if n is not None],
                                 unmapped=None in mapped)
        return result


if __name__=="__main__":
    events.create(create_engine_from_url(os.environ["DATABASE_URL"]),checkfirst=True)
