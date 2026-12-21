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
