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
from taxgram.exercise_server import app as public
from taxgram.persistence import create_engine_from_url, create_schema


def test_demo_queue():
    with TestClient(public) as c:
        original = c.get("/sample/firm").json()
        schedule, wage, intake = original
        assert schedule["matched"] == 5 and schedule["priority"] == "Priority"
        assert "1040 9" in schedule["holds"]
        assert wage["priority"] == "Priority"
        assert intake["priority"] == "Intake"
        assert c.get("/sample/firm?corrected=true").json()[1]["priority"] == "Matched"
        assert c.get("/sample/firm").json() == original
        assert c.post("/v1/private/clients/a/2025/work").status_code == 404


def test_claim_recheck_and_isolation(tmp_path):
    engine = create_engine_from_url("sqlite:///" + str(tmp_path / "work.db"))
    create_schema(engine)
    service = TaxpayerEvidenceIngestion(FilesystemEvidenceVault(tmp_path / "vault"),
                                        SQLAlchemyEvidenceRepository(engine))
    api = FastAPI()
    api.include_router(router)
    c = TestClient(api)
    endpoint = "/v1/private/clients/a/2025/work"

    def login(user, role=TaxGramRole.REVIEWER, firm="firm"):
        api.dependency_overrides[require_authenticated_principal] = lambda: AuthenticatedPrincipal(
            user, firm, frozenset({"a"}), frozenset({role}))

    def upload(width):
        pdf = PdfWriter()
        pdf.add_blank_page(width=width, height=300)
        b = BytesIO()
        pdf.write(b)
        service.ingest_pdf("firm", "a", 2025, "OTHER", "PRIVATE.pdf", b.getvalue())

    def update(work, action):
        return c.post(endpoint, json=dict(snapshot=work["snapshot"], revision=work["revision"],
                                          action=action))

    assert c.post(endpoint).status_code == 401
    with patch("taxgram.case_review.get_evidence_ingestion", return_value=service):
        login("reader", TaxGramRole.TAXPAYER)
        assert c.post(endpoint).status_code == 403
        login("first")
        assert c.post(endpoint.replace("/a/","/b/")).status_code == 403
        result = c.post(endpoint)
        assert "no-store" in result.headers["cache-control"]
        blank = result.json()["work"]
        owned = update(blank,"claim").json()["work"]
        assert owned["mine"]
        assert update(owned,"Triaged").status_code == 422
        upload(230)
        assert update(owned,"Waiting").status_code == 409
        response = c.post(endpoint)
        assert all(word not in response.text for word in ["PRIVATE.pdf", "digest", "facts", "ledger"])
        current = response.json()["work"]
        assert current["stage"] == "Recheck"
        done = update(current,"Triaged").json()["work"]
        assert done["stage"] == "Triaged"
        login("second")
        assert update(current,"claim").status_code == 409
        assert update(done,"release").status_code == 403
        assert update(done,"Waiting").status_code == 403
        login("second", TaxGramRole.PREPARER)
        assert not c.post(endpoint).json()["work"]["editable"]
        assert update(done,"release").status_code == 403
        login("first", firm="elsewhere")
        assert c.post(endpoint).json()["work"]["revision"] == 0
        login("first")
        upload(250)
        changed = c.post(endpoint).json()["work"]
        assert changed["stage"] == "Recheck"
        assert update(done,"release").status_code == 409
        released = update(changed,"release").json()["work"]
        login("second")
        new = update(released,"claim").json()["work"]
        assert new["owner"] == "second"
        assert update(released,"claim").status_code == 409
        assert new["history"][1]["stage"] == "Unassigned"
    engine.dispose()
