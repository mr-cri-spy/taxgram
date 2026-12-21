from io import BytesIO
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from taxgram.auth_dependencies import require_authenticated_principal
from taxgram.authorization import AuthenticatedPrincipal, TaxGramRole
from taxgram.case_review import router
from taxgram.evidence import FilesystemEvidenceVault
from taxgram.evidence_ingestion import TaxpayerEvidenceIngestion
from taxgram.evidence_persistence import SQLAlchemyEvidenceRepository
from taxgram.exercise_server import app as sample
from taxgram.persistence import create_engine_from_url, create_schema


def test_correction():
    with TestClient(sample) as c:
        url = "/sample/review"
        before = c.get(url).json()
        assert before["checks"][0]["candidate_cents"] is None
        assert before["checks"][0]["status"] == "review"
        after = c.get(url + "?omit_original=true&corrected=true").json()
        assert all(line["status"] == "match" for line in after["checks"])
        assert after["checks"][0]["inputs"] == [2]
        assert len(after["documents"]) == 5
        assert c.get(url + "?second=true").json()["documents"] == []
        assert c.get(url).json() == before
        assert c.get("/v1/private/clients").status_code == 404


def test_scoped_review(tmp_path):
    engine = create_engine_from_url("sqlite:///" + str(tmp_path / "test.db"))
    create_schema(engine)
    service = TaxpayerEvidenceIngestion(FilesystemEvidenceVault(tmp_path / "vault"),
                                        SQLAlchemyEvidenceRepository(engine))
    for kind, width in [("OTHER", 200), ("PREPARED_RETURN", 250)]:
        pdf = PdfWriter()
        pdf.add_blank_page(width=width, height=300)
        b = BytesIO()
        pdf.write(b)
        for _ in range(2):
            service.ingest_pdf("firm", "a", 2025, kind, "file.pdf", b.getvalue())
    api = FastAPI()
    api.include_router(router)
    c = TestClient(api)
    path = "/v1/private/clients"
    assert c.get(path).status_code == 401

    def login(firm, role):
        api.dependency_overrides[require_authenticated_principal] = lambda: AuthenticatedPrincipal(
            "subject", firm, frozenset({"a", "b"}), frozenset({role}))

    with patch("taxgram.case_review.get_evidence_ingestion", return_value=service):
        login("firm", TaxGramRole.PREPARER)
        assert c.get(path).json()["clients"] == ["a", "b"]
        r = c.post(path + "/a/2025", json={})
        assert "no-store" in r.headers["cache-control"]
        assert len(r.json()["documents"]) == 2
        assert c.post(path + "/b/2025", json={}).json()["documents"] == []
        assert c.post(path + "/x/2025", json={}).status_code == 403
        assert c.post(path + "/a/2025", json={"decisions":{"stale":"exclude"}}).status_code == 409
        endpoint = path + "/a/2025/decisions"
        state = r.json()["ledger"]
        digest = r.json()["documents"][0]["digest"]
        payload = dict(revision=0, snapshot=state["snapshot"], reason="Superseded copy",
                       decisions={digest:"exclude"})
        assert c.post(endpoint, json=payload).status_code == 403
        login("firm", TaxGramRole.REVIEWER)
        assert c.post(endpoint, json={**payload,"reason":"  "}).status_code == 422
        saved = c.post(endpoint, json=payload)
        assert saved.status_code == 200, saved.text
        assert c.post(endpoint, json=payload).status_code == 409
        reload = c.post(path+"/a/2025", json={}).json()
        assert reload["documents"][0]["decision"] == "exclude"
        assert reload["ledger"]["history"][0]["actor"]=="subject"
        assert c.post(path+"/b/2025",json={}).json()["ledger"]["revision"]==0
        payload.update(revision=1, decisions={digest:"pending"},reason="Recheck")
        assert c.post(endpoint,json=payload).status_code == 200
        payload.update(revision=2, decisions={digest:"include"})
        extra = PdfWriter()
        extra.add_blank_page(width=400,height=300)
        stream = BytesIO()
        extra.write(stream)
        service.ingest_pdf("firm","a",2025,"OTHER","extra.pdf",stream.getvalue())
        assert c.post(endpoint,json=payload).status_code == 409
        assert c.post(path+"/a/2025",json={}).json()["ledger"]["evidence_changed"]
        login("other", TaxGramRole.REVIEWER)
        assert c.post(path + "/a/2025", json={}).json()["documents"] == []
        login("firm", TaxGramRole.TAXPAYER)
        result = c.post(path + "/a/2025", json={}).json()
        assert len(result["documents"]) == 2 and "ledger" not in result
        assert "facts" not in result["documents"][0] and "checks" not in result
        assert c.post(path + "/a/2025", json={"decisions":{"x":"include"}}).status_code == 403
    engine.dispose()
