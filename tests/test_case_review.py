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
        sim = {"scenario":dict(snapshot=r.json()["lab"]["snapshot"],source="1/path/basis",first=0,second=1)}
        assert c.post(path+"/x/2025/investigate",json=sim).status_code == 403
        assert c.post(path+"/b/2025/investigate",json=sim).status_code == 409
        assert c.post(path+"/a/2025/investigate",json=sim).status_code == 422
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
        assert c.post(path+"/a/2025/investigate",json=sim).status_code == 409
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
        assert c.post(path+"/a/2025/investigate",json=sim).status_code == 403
        assert "lab" not in result and "answers" not in result
        assert len(result["documents"]) == 2 and "ledger" not in result
        assert "facts" not in result["documents"][0] and "checks" not in result
        assert c.post(path + "/a/2025", json={"decisions":{"x":"include"}}).status_code == 403
    engine.dispose()


def test_revised_comparison_does_not_change_income_or_clear_other_holds():
    with TestClient(sample) as client:
        path = "/sample/schedules"
        original = client.get(path).json()
        revised = client.get(path + "?revised=true").json()
        assert [a["key"] for a in original["actions"]] == ["trades", "rental", "coverage"]
        assert [a["key"] for a in revised["actions"]] == ["rental", "coverage"]
        assert original["actions"][0]["documents"] == [1, 6]
        assert revised["documents"][5]["decision"] == "exclude"
        assert revised["analysis"]["dates"][0]["reference_id"] == 13
        for report in (original, revised):
            assert report["graph"]["income"]["scenario"] == 9660000
            assert report["graph"]["nodes"]["1040 9"]["value"] is None
            assert report["graph"]["nodes"]["1040 8"]["value"] is None
        assert original == client.get(path).json()


def test_request_scope_and_redaction():
    from taxgram.private_case import review_actions

    with TestClient(sample) as client:
        path = "/sample/review"
        report = client.get(path).json()
        assert [a["key"] for a in report["actions"]] == ["wages"]
        assert report["actions"][0]["documents"] == [1, 2]
        for doc in report["documents"]:
            doc.update(filename="SECRET", digest="SECRET")
        report["case"] = "SECRET"
        report["ledger"] = {"reason":"SECRET"}
        assert "SECRET" not in str(review_actions(report))
        assert not client.get(path+"?second=true").json()["actions"]
        assert not client.get(path+"?omit_original=true&corrected=true").json()["actions"]
        mismatch = client.get(path+"?original=true&omit_corrected=true").json()
        assert mismatch["actions"][0]["request"] is None
