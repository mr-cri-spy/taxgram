"""Reviewer-controlled OCR decisions for one case, document and tax year."""
from datetime import UTC, datetime
import os
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import JSON, Column, Integer, String, Table, insert, inspect, select
from sqlalchemy.exc import IntegrityError

from .persistence import create_engine_from_url, metadata
from .scan import verified_facts

events = Table("taxgram_scan_reviews", metadata,
    Column("firm", String(128), primary_key=True),
    Column("client", String(128), primary_key=True),
    Column("year", Integer, primary_key=True),
    Column("digest", String(64), primary_key=True),
    Column("revision", Integer, primary_key=True),
    Column("actor", String(256), nullable=False),
    Column("recorded", String(40), nullable=False),
    Column("decision", String(16), nullable=False),
    Column("source", JSON, nullable=False),
    Column("facts", JSON, nullable=False))


class ScanAction(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    digest: str = Field(pattern="^[a-f0-9]{64}$")
    revision: int = Field(ge=0)
    snapshot: str = Field(pattern="^[a-f0-9]{64}$")
    ledger_revision: int = Field(ge=0)
    action: Literal["inspect", "verify", "withdraw"]
    fingerprint: str | None = Field(default=None, pattern="^[a-f0-9]{64}$")
    amounts: dict[str, int] = Field(default_factory=dict, max_length=2)
    attested: bool = False


def enabled():
    return os.environ.get("TAXGRAM_SCAN_ENABLED", "").lower() == "true"


def apply_reviews(engine, tenant, client, records):
    candidates = {key: d for key, d in records.items() if d.get("scan")}
    if not candidates or not inspect(engine).has_table(events.name):
        return
    t = events.c
    latest = (select(t.digest, t.revision).filter_by(firm=tenant, client=client, year=2025)
              .where(t.digest.in_(candidates)).order_by(t.revision.desc()))
    with engine.connect() as conn:
        for digest, revision in conn.execute(latest):
            doc = candidates[digest]
            if doc["scan"]["revision"]:
                continue
            row = conn.execute(select(events).filter_by(
                firm=tenant, client=client, year=2025, digest=digest, revision=revision
            )).mappings().one()
            doc["scan"].update(revision=revision, decision=row["decision"],
                               actor=row["actor"], recorded=row["recorded"])
            if row["decision"] == "verified":
                doc.update(form=row["source"]["form"], facts=row["facts"])
                doc["scan"]["source"] = row["source"]
    for doc in candidates.values():
        doc["scan"]["enabled"] = enabled()


def record(engine, principal, client, body, scan):
    verified = body.action == "verify"
    if not body.attested:
        raise HTTPException(422, "Explicit review required")
    if verified:
        if body.fingerprint != scan["fingerprint"]:
            raise HTTPException(409, "Reading changed. Inspect the source again.")
        try:
            facts = verified_facts(scan, body.amounts)
        except ValueError as exc:
            raise HTTPException(422, "Check all mapped amounts") from exc
        source = {key: scan[key] for key in ("fingerprint", "fields", "page", "form", "engine")}
    else:
        if body.amounts or body.fingerprint:
            raise HTTPException(422, "Withdrawal takes no amounts")
        facts, source = {}, {}
    try:
        with engine.begin() as conn:
            conn.execute(insert(events).values(
                firm=principal.tenant_id, client=client, year=2025, digest=body.digest,
                revision=body.revision + 1, actor=principal.subject_id,
                recorded=datetime.now(UTC).isoformat(), source=source, facts=facts,
                decision="verified" if verified else "withdrawn"))
    except IntegrityError as exc:
        raise HTTPException(409, "Review changed. Reload this case.") from exc


if __name__ == "__main__":
    events.create(create_engine_from_url(os.environ["DATABASE_URL"]), checkfirst=True)
