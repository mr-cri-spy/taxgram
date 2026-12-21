from io import BytesIO
from shutil import which
from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pypdf import PdfReader, PdfWriter

from taxgram.auth_dependencies import require_authenticated_principal
from taxgram.authorization import AuthenticatedPrincipal, TaxGramRole
from taxgram.case_review import router
from taxgram.evidence import FilesystemEvidenceVault
from taxgram.evidence_ingestion import TaxpayerEvidenceIngestion
from taxgram.evidence_persistence import SQLAlchemyEvidenceRepository
from taxgram.exercise_server import app as public
from taxgram.persistence import create_engine_from_url, create_schema
from taxgram.scan import classify, verified_facts
from taxgram.scan_sample import example, sample_pdf


def tsv(*lines):
    rows = ["header"]
    for i, line in enumerate(lines):
        for j, word in enumerate(line.split()):
            rows.append(f"5\t1\t1\t1\t{i}\t{j}\t{100*j}\t{30*i}\t90\t20\t88.7\t{word}")
    return "\n".join(rows)


@pytest.mark.parametrize("header", [
    "W-2c 2025", "CORRECTED 1099-INT 2025", "1099-INT 2024", "1099-INT",
    "1099-INT 2025 2024", "1099-INT 2025 1099-DIV", "2025 1099-B",
])
def test_unsupported_or_uncertain_form(header):
    assert not classify(tsv(header, "1 Interest income 310.00"))["ready"]


@pytest.mark.parametrize("reading", [
    "3I0.00", "310", "310.0", "1,23.00", "-23.00", "10.00 11.00", "123456789", "", "- 23.00", "2 110.00",
])
def test_no_guessing_amounts(reading):
    result = classify(tsv("1099-INT 2025", "1 Interest income " + reading))
    assert result["fields"][0]["cents"] is None
    with pytest.raises(ValueError):
        verified_facts(result, {"2b": 1000})


def test_coordinates_deduplication_and_redaction():
    heading = "1 Interest income $310.00"
    data = classify(tsv("Form1099-INT 2025", "Private name 000123456", heading))
    assert "Private" not in str(data) and "000123456" not in str(data)
    field, = data["fields"]
    assert (field["confidence"], field["bounds"], field["cents"]) == (88, [300, 60, 90, 20], 31000)
    assert verified_facts(data, {"2b": 0})["2b"]["cents"] == 0
    assert not classify(tsv("1099-INT 2025", heading, heading))["ready"]
    for bad in ({"2b": True}, {"2b": -100}, {"1a": 10}, {}, {"2b": 5, "3b": 10}):
        with pytest.raises(ValueError):
            verified_facts(data, bad)


def test_1099_variants():
    interest = classify(tsv("Form1099-INT 2025", "] Interestincome 310.00"))
    assert interest["fields"][0]["cents"] == 31000
    div = classify(tsv("Form 1099-DIV 2025", "la Total ordinary dividends 120.00",
                       "1b Qualified dividends", "90.00"))
    assert [f["line"] for f in div["fields"]] == ["3b", "3a"]
    assert div["ready"]
    with pytest.raises(ValueError):
        verified_facts(div, {"3a": 10000, "3b": 8000})


def test_public_exercise_does_not_accept_documents():
    c = TestClient(public)
    assert c.post("/sample/scan", files={"file": ("scan.pdf", b"demo")}).status_code == 405
    assert c.post("/v1/private/clients/a/2025/scan").status_code == 404


@pytest.mark.skipif(not all(which(t) for t in ("pdftoppm", "tesseract", "prlimit")),
                    reason="OCR binaries unavailable")
def test_image_only_sample_real_engine():
    assert not PdfReader(BytesIO(sample_pdf())).pages[0].extract_text().strip()
    scan = example()
    assert scan["form"] == "W-2" and scan["ready"]
    assert [f["cents"] for f in scan["fields"]] == [5250000, 510000]
    client = TestClient(public)
    before = client.get("/sample/scan").json()
    after = client.get("/sample/scan?confirmed=true").json()
    for key in ("1040 1a", "1040 25a"):
        assert before["graph"]["nodes"][key]["value"] is None
        assert after["graph"]["nodes"][key]["state"] == "match"
    assert client.get("/sample/scan").json()["scan_example"]["verified"] is False


def test_scoped_review_and_withdrawal(tmp_path, monkeypatch):
    engine = create_engine_from_url(f"sqlite:///{tmp_path / 'test.db'}")
    create_schema(engine)
    service = TaxpayerEvidenceIngestion(FilesystemEvidenceVault(tmp_path / "files"),
                                        SQLAlchemyEvidenceRepository(engine))
    pdf = PdfWriter()
    pdf.add_blank_page(width=240, height=300)
    stream = BytesIO()
    pdf.write(stream)
    for tenant, client in (("firm", "a"), ("other", "a"), ("firm", "b")):
        service.ingest_pdf(tenant, client, 2025, "OTHER", "input.pdf", stream.getvalue())
    api = FastAPI()
    api.include_router(router)
    c = TestClient(api)
    path = "/v1/private/clients/a/2025"

    def login(role, firm="firm", account="a"):
        api.dependency_overrides[require_authenticated_principal] = lambda: AuthenticatedPrincipal(
            "staff-id", firm, frozenset({account}), frozenset({TaxGramRole(role)}))

    def review():
        return c.post(path, json={}).json()

    def send(**change):
        return c.post(path + "/scan", json={**base, **change})

    def snapshot(report):
        doc, = report["documents"]
        return dict(snapshot=report["ledger"]["snapshot"], ledger_revision=report["ledger"]["revision"],
                    digest=doc["digest"], revision=doc["scan"]["revision"], action="inspect")

    scan = dict(**classify(tsv("1099-INT 2025", "1 Interest income 310.00")),
                image="SYNTHETIC", page=1, engine="test", fingerprint="a"*64)
    with patch("taxgram.case_review.get_evidence_ingestion", return_value=service), patch(
        "taxgram.case_review.recognize", return_value=scan
    ) as engine_call:
        monkeypatch.delenv("TAXGRAM_SCAN_ENABLED", raising=False)
        login("preparer")
        base = snapshot(review())
        assert send().status_code == 503
        monkeypatch.setenv("TAXGRAM_SCAN_ENABLED", "true")
        login("taxpayer")
        assert send().status_code == 403 and "scan" not in review()["documents"][0]
        login("reviewer", account="b")
        assert send().status_code == 403
        engine_call.assert_not_called()
        login("preparer")
        assert c.post(path + "/work").json()["pending_scans"] == 1
        result = send()
        assert result.json()["image"] == "SYNTHETIC" and "no-store" in result.headers["cache-control"]
        assert not review()["documents"][0]["facts"]
        verify = dict(action="verify", amounts={"2b": 32000}, fingerprint="a"*64, attested=True)
        assert send(**verify).status_code == 403
        login("reviewer")
        for key, value, code in (("fingerprint", "b"*64, 409), ("snapshot", "a"*64, 409),
                                 ("amounts", {"1a": 1}, 422), ("attested", False, 422)):
            assert send(**{**verify, key: value}).status_code == code
        assert send(**verify).status_code == 200
        assert send(**verify).status_code == 409
        updated = review()
        assert c.post(path + "/work").json()["pending_scans"] == 0
        assert updated["graph"]["nodes"]["1040 2b"]["value"] == 32000
        assert "SYNTHETIC" not in str(updated)
        assert updated["documents"][0]["scan"]["source"]["fields"][0]["cents"] == 31000
        assert updated["ledger"]["snapshot"] != base["snapshot"]
        login("reviewer", firm="other")
        assert not review()["documents"][0]["facts"]
        login("reviewer", account="b")
        assert not c.post(path.replace("/a/", "/b/"), json={}).json()["documents"][0]["facts"]
        login("reviewer")
        base = snapshot(updated)
        assert send(action="withdraw", attested=True).status_code == 200
        assert review()["graph"]["nodes"]["1040 2b"]["value"] is None
    engine.dispose()
