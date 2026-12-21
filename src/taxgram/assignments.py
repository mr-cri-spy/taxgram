"""Optional append-only reviewer ownership and triage progress."""
from datetime import UTC, datetime
import os
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Column, Integer, String, Table, insert, inspect, select
from sqlalchemy.exc import IntegrityError

from .persistence import metadata, create_engine_from_url

events = Table("taxgram_case_work", metadata,
    Column("firm", String(128), primary_key=True),
    Column("client", String(128), primary_key=True),
    Column("year", Integer, primary_key=True),
    Column("revision", Integer, primary_key=True),
    Column("snapshot", String(64), nullable=False),
    Column("actor", String(256), nullable=False),
    Column("owner", String(256)),
    Column("stage", String(32), nullable=False),
    Column("recorded", String(40), nullable=False))


class Update(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: int = Field(ge=0)
    snapshot: str = Field(pattern="^[a-f0-9]{64}$")
    action: Literal["claim","release","Reviewing","Waiting","Triaged"]


def assignment(engine, principal, report, reviewer, update=None):
    scope = dict(firm=principal.tenant_id, client=report["case"], year=2025)
    snapshot = report["lab"]["snapshot"]
    enabled = inspect(engine).has_table(events.name)
    with engine.begin() as conn:
        rows = []
        if enabled:
            query = select(events).filter_by(**scope).order_by(events.c.revision.desc()).limit(8)
            rows = list(conn.execute(query).mappings())
        last = rows[0] if rows else {}
        owner = last.get("owner")
        revision = last.get("revision",0)
        stale = bool(last and last["snapshot"] != snapshot)
        stage = "Recheck" if stale else last.get("stage","Unassigned")
        actor = principal.subject_id
        if update:
            if not enabled:
                raise HTTPException(503,"Case work table unavailable")
            if not reviewer:
                raise HTTPException(403,"Reviewer required")
            if update.revision != revision or update.snapshot != snapshot:
                raise HTTPException(409,"Refresh to see updated case")
            if update.action=="claim":
                if owner is not None:
                    raise HTTPException(409,"Already assigned")
                owner,stage = actor,"Reviewing"
            elif owner!=actor:
                raise HTTPException(403,"Only the current reviewer can update this case")
            elif update.action=="release":
                owner,stage = None,"Unassigned"
            else:
                if update.action=="Triaged" and not any(
                        d["decision"]!="exclude" for d in report["documents"]):
                    raise HTTPException(422,"Empty case")
                stage=update.action
            revision+=1
            event=dict(**scope,revision=revision,snapshot=snapshot,actor=actor,owner=owner,
                       stage=stage,recorded=datetime.now(UTC).isoformat())
            try:
                conn.execute(insert(events).values(**event))
            except IntegrityError as exc:
                raise HTTPException(409,"Assignment changed") from exc
            rows.insert(0,event)
        return dict(owner=owner,mine=bool(owner and actor==owner),stage=stage,
                    editable=enabled and reviewer,revision=revision,snapshot=snapshot,
                    history=[{k:r[k] for k in ("actor","stage","recorded")} for r in rows[:8]])


if __name__=="__main__":
    events.create(create_engine_from_url(os.environ["DATABASE_URL"]),checkfirst=True)
