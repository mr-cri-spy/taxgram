"""Append-only document selections. Never promote preview values into filed facts."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os

from fastapi import HTTPException
from sqlalchemy import Column, Integer, JSON, String, Table, insert, inspect, select
from sqlalchemy.exc import IntegrityError

from .persistence import metadata, create_engine_from_url

events = Table("taxgram_document_decisions", metadata,
    Column("firm", String(128), primary_key=True),
    Column("client", String(128), primary_key=True),
    Column("year", Integer, primary_key=True),
    Column("revision", Integer, primary_key=True),
    Column("actor", String(256), nullable=False),
    Column("recorded", String(40), nullable=False),
    Column("reason", String(500), nullable=False),
    Column("snapshot", String(64), nullable=False),
    Column("changes", JSON, nullable=False),
    Column("selections", JSON, nullable=False))


def journal(engine, principal, client, records, save=None):
    # Keep existing snapshots stable until the first OCR decision.
    identity = [(key, d["role"], d["scan"]["revision"]) if d.get("scan", {}).get("revision")
                else (key, d["role"]) for key, d in records.items()]
    snapshot = sha256(json.dumps(sorted(identity)).encode()).hexdigest()
    if not inspect(engine).has_table(events.name):
        if save:
            raise HTTPException(503,"Review ledger not initialized")
        return dict(enabled=False, revision=0, selections={}, history=[], snapshot=snapshot)
    scope = dict(firm=principal.tenant_id,client=client,year=2025)
    query = select(events).filter_by(**scope).order_by(events.c.revision.desc()).limit(20)
    with engine.begin() as conn:
        rows = list(conn.execute(query).mappings())
        revision=rows[0]["revision"] if rows else 0
        selections=dict(rows[0]["selections"]) if rows else {}
        changed_set=bool(rows and rows[0]["snapshot"]!=snapshot)
        if changed_set:
            # A confirmation applies only to the exact evidence and OCR revisions reviewed.
            selections = {key: "pending" if value == "distinct" else value
                          for key, value in selections.items()}
        if save:
            if revision!=save.revision or snapshot!=save.snapshot:
                raise HTTPException(409,"Evidence or decisions changed. Refresh this case.")
            if not save.reason.strip() or save.decisions.keys()-records.keys():
                raise HTTPException(422,"Provide a reason and valid document selections")
            changes=[]
            for key,value in save.decisions.items():
                previous=selections.get(key,"pending")
                if previous!=value:
                    changes.append(dict(document=key,previous=previous,current=value))
                    selections[key]=value
            if not changes:
                raise HTTPException(422,"No changed decisions")
            data=dict(**scope,revision=revision+1,actor=principal.subject_id,
                      recorded=datetime.now(timezone.utc).isoformat(),reason=save.reason.strip(),
                      snapshot=snapshot,changes=changes,selections=selections)
            try:
                conn.execute(insert(events).values(**data))
            except IntegrityError as exc:
                raise HTTPException(409,"A newer review was recorded. Reload.") from exc
            rows.insert(0,data)
            revision+=1
            changed_set=False
        history=[{k:r[k] for k in ("revision","recorded","reason","actor","changes")} for r in rows[:20]]
    return dict(enabled=True,revision=revision,history=history,selections=selections,
                snapshot=snapshot,evidence_changed=changed_set)


if __name__=="__main__":
    events.create(create_engine_from_url(os.environ["DATABASE_URL"]),checkfirst=True)
