from datetime import UTC, datetime, timedelta
from io import BytesIO
from unittest.mock import patch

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
from taxgram.exercise_server import app as public
from taxgram.persistence import create_engine_from_url,create_schema
from taxgram.portal import REASONS, queue_summary


@pytest.fixture
def session(tmp_path):
    engine=create_engine_from_url("sqlite:///"+str(tmp_path/"test.db"))
    create_schema(engine)
    service=TaxpayerEvidenceIngestion(FilesystemEvidenceVault(tmp_path/"files"),SQLAlchemyEvidenceRepository(engine))
    api=FastAPI()
    api.include_router(router)
    def login(role,firm="firm",account="a"):
        api.dependency_overrides[require_authenticated_principal]=lambda:AuthenticatedPrincipal(
            "private-actor-"+role,firm,frozenset({account}),frozenset({TaxGramRole(role)}))
    with patch("taxgram.case_review.get_evidence_ingestion",return_value=service):
        yield TestClient(api),login
    engine.dispose()


base="/v1/private/clients/a/2025"
url=base+"/portal"


def upload(c,width=120,role="input",path=base):
    writer=PdfWriter()
    writer.add_blank_page(width=width,height=240)
    stream=BytesIO()
    writer.write(stream)
    return c.post(path+"/intake",data=dict(role=role),
                  files={"file":(role+".pdf",stream.getvalue(),"application/pdf")}).json()["attachment"]


def act(c,action,revision,**extra):
    return c.post(url,json=dict(topic="wages",revision=revision,action=action,**extra))


def test_loop(session):
    c,login=session
    assert c.post(url).status_code==401
    login("reviewer")
    assert act(c,"request",0).status_code==200
    assert act(c,"request",0).status_code==409
    assert act(c,"accept",1).status_code==409
    login("taxpayer")
    assert act(c,"request",1).status_code==403
    f=upload(c)
    assert upload(c)==f
    assert act(c,"submit",1,files=[f,f]).status_code==422
    assert act(c,"submit",1,files=[f]).status_code==200
    assert act(c,"accept",2).status_code==403
    login("reviewer")
    assert c.post(base+"/work").json()["portal"]["submitted"]==1
    response=c.post(url+"/file",json={"evidence":f})
    assert response.content.startswith(b"%PDF-") and "no-store" in response.headers["cache-control"]
    assert act(c,"return",2,reason="internal note").status_code==422
    assert act(c,"return",2,reason=REASONS[0]).status_code==200
    login("taxpayer")
    assert c.post(url+"/file",json={"evidence":f}).status_code==403
    r=c.post(url)
    assert "private-actor" not in r.text and "no-store" in r.headers["cache-control"]
    assert r.json()["requests"][0]["reason"]==REASONS[0]
    second=upload(c,160)
    assert act(c,"submit",3,files=[second]).status_code==200
    login("reviewer")
    assert act(c,"accept",2).status_code==409
    assert act(c,"accept",4).status_code==200
    progress=c.post(base+"/work").json()["portal"]
    assert progress["accepted"]==1
    assert progress["review_days"] is None and progress["client_days"] is None
    login("taxpayer")
    row=c.post(url).json()["requests"][0]
    assert row["state"]=="Accepted" and row["files"]==[second]
    login("reviewer")
    assert act(c,"reopen",5,reason=REASONS[2]).status_code==200


def test_boundaries(session):
    c,login=session
    login("reviewer")
    assert act(c,"request",0).status_code==200
    login("preparer")
    ref=upload(c,170,"reference")
    assert act(c,"accept",1).status_code==403
    login("taxpayer",account="b")
    assert c.post(url).status_code==403
    b=upload(c,path=base.replace("/a/","/b/"))
    login("taxpayer",firm="another")
    assert c.post(url).json()["requests"]==[]
    other=upload(c)
    login("taxpayer")
    assert not c.post(url).json()["documents"]
    for foreign in [ref,b,other]:
        assert act(c,"submit",1,files=[foreign]).status_code==422
    login("reviewer")
    for foreign in [ref,b,other]:
        assert c.post(url+"/file",json={"evidence":foreign}).status_code==404
    assert c.post(url).json()["requests"][0]["revision"]==1


def test_public_isolation():
    c=TestClient(public)
    assert c.post(url).status_code==404
    assert c.post(url+"/file").status_code==404
    assert c.post(base+"/intake").status_code==404


def test_queue_age_uses_full_days_and_oldest_open_request():
    now = datetime(2026, 1, 16, tzinfo=UTC)

    def event(state, hours):
        return dict(state=state, recorded=(now-timedelta(hours=hours)).isoformat())

    rows = [event("Requested", 167), event("Correction", 168), event("Accepted", 500),
            event("Submitted", 48), event("Submitted", 47)]
    assert queue_summary(rows, now) == dict(waiting=2, submitted=2, accepted=1,
                                            client_days=7, review_days=2)
    assert queue_summary([rows[0]], now)["client_days"] == 6
    assert queue_summary([rows[-1]], now)["review_days"] == 1
    assert queue_summary([event("Requested", -1)], now)["client_days"] == 0


def test_reminder_approval_history_and_cooldown(session):
    c, login = session
    start = datetime(2026, 1, 1, tzinfo=UTC)
    login("reviewer")
    with patch("taxgram.portal.datetime", wraps=datetime) as clock:
        clock.now.return_value = start
        assert act(c, "request", 0).status_code == 200
        clock.now.return_value = start + timedelta(days=7, seconds=-1)
        assert act(c, "remind", 1).status_code == 409
        clock.now.return_value = start + timedelta(days=7)
        assert c.post(base+"/work").json()["portal"]["reminders_due"] == 1
        for role in ["taxpayer", "preparer"]:
            login(role)
            assert act(c, "remind", 1).status_code == 403
        login("reviewer")
        assert act(c, "remind", 1, reason="custom").status_code == 422
        assert act(c, "remind", 1, files=["abc"]).status_code == 422
        assert act(c, "remind", 1).json()["history"][0]["action"] == "Reminder posted"
        assert act(c, "remind", 1).status_code == 409
        assert act(c, "remind", 2).status_code == 409
        q = c.post(base+"/work").json()["portal"]
        assert q["client_days"] == 7 and q["reminders_due"] == 0
        login("taxpayer")
        response = c.post(url)
        assert response.json()["requests"][0]["reminded"]
        assert not response.json()["history"] and "private-actor" not in response.text
        login("reviewer", firm="other")
        assert c.post(url).json()["history"] == []
        login("reviewer")
        clock.now.return_value = start + timedelta(days=14)
        assert act(c, "remind", 2).status_code == 200
        assert c.post(base+"/work").json()["portal"]["client_days"] == 14
        login("taxpayer")
        f = upload(c)
        assert act(c, "submit", 3, files=[f]).status_code == 200
        login("reviewer")
        clock.now.return_value += timedelta(days=8)
        assert act(c, "remind", 4).status_code == 409
        assert act(c, "return", 4, reason=REASONS[0]).status_code == 200
        clock.now.return_value += timedelta(days=7)
        data = act(c, "remind", 5).json()
        row = data["requests"][0]
        assert row["reason"] == REASONS[0] and row["files"] == [f]
        assert row["state"] == "Correction" and not row["reminder_due"]
        assert sorted(e["revision"] for e in data["history"]) == list(range(1, 7))


def test_missing_evidence_walkthrough_is_read_only():
    c = TestClient(public)
    stages = [c.get("/sample/gaps", params={"step": i}).json() for i in range(5)]
    assert [r["gaps"][0]["status"] for r in stages] == [
        "missing", "waiting", "review", "submitted", "resolved"
    ]
    assert [r["graph"]["nodes"]["1040 2b"]["value"] for r in stages] == [
        None, None, 28000, 31000, 31000
    ]
    assert stages[-1]["answers"]["1040 2b"]["inputs"] == [6]
    assert c.get("/sample/gaps").json() == stages[0]
    assert c.get("/sample/gaps?step=5").status_code == 422
    assert c.post(base + "/gap-request").status_code == 404


def test_gap_rules_avoid_false_requests_and_false_resolution():
    from taxgram.exercise_server import gap_walkthrough
    from taxgram.operations import evidence_gaps

    report = gap_walkthrough(0)
    line = next(c for c in report["checks"] if c["line"] == "2b")
    line["expected_cents"] = 0
    assert evidence_gaps(report, {}) == []
    line["expected_cents"] = None
    assert evidence_gaps(report, {}) == []
    line["expected_cents"] = 31000
    report["documents"].append(dict(role="input", form="Review", decision="pending"))
    assert evidence_gaps(report, {})[0]["status"] == "review"
    report["documents"][-1].update(form="1099-INT", decision="exclude")
    assert evidence_gaps(report, {})[0]["status"] == "review"
    report = gap_walkthrough(4)
    for linked in ([], [2], [6, 2]):
        wrong = {"interest": dict(state="Accepted", documents=linked)}
        assert evidence_gaps(report, wrong)[0]["status"] == "review"
    accepted = {"interest": dict(state="Accepted", documents=[6])}
    assert evidence_gaps(gap_walkthrough(2), accepted)[0]["status"] == "review"
    assert evidence_gaps(report, accepted)[0]["status"] == "resolved"
    accepted["interest"]["state"] = "Correction"
    assert evidence_gaps(report, accepted)[0]["status"] == "waiting"


def test_group_requests_and_stale_guard(session):
    c, login = session
    endpoint = base + "/gap-request"
    login("preparer")
    upload(c, role="reference")
    ref = dict(form="1040", facts={line: dict(box=line, cents=1000)
                                    for line in ("1a", "25a", "3a", "3b")}, path={})
    with patch("taxgram.case_review.extract", return_value=ref):
        report = c.post(base, json={}).json()
        assert [g["lines"] for g in report["gaps"]] == [["1a", "25a"], ["3a", "3b"]]
        assert not report["can_request"]
        payload = dict(topic="wages", revision=0, snapshot=report["ledger"]["snapshot"])
        for role in ["preparer", "taxpayer"]:
            login(role)
            assert c.post(endpoint, json=payload).status_code == 403
        assert "gaps" not in c.post(base, json={}).json()
        login("reviewer", account="b")
        assert c.post(endpoint, json=payload).status_code == 403
        login("reviewer", firm="elsewhere")
        assert c.post(endpoint, json=payload).status_code == 409
        login("reviewer")
        for change in [dict(revision=1), dict(snapshot="0"*64), dict(topic="interest")]:
            assert c.post(endpoint, json={**payload, **change}).status_code == 409
        assert c.post(endpoint, json={**payload, "message": "private"}).status_code == 422
        assert c.post(url).json()["requests"] == []
        assert c.post(endpoint, json=payload).status_code == 200
        assert c.post(endpoint, json=payload).status_code == 409
        assert len(c.post(url).json()["requests"]) == 1
        assert c.post(base + "/work").json()["open_gaps"] == 2
        login("taxpayer")
        assert "1000" not in str(c.post(url).json()["topics"])
