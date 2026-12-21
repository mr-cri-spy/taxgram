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
from taxgram.intake import identity, signals
from taxgram.persistence import create_engine_from_url, create_schema
from taxgram.private_case import preview


def test_duplicate_role_and_scope(tmp_path):
    engine = create_engine_from_url("sqlite:///" + str(tmp_path / "work.db"))
    create_schema(engine)
    service = TaxpayerEvidenceIngestion(FilesystemEvidenceVault(tmp_path / "vault"),
                                        SQLAlchemyEvidenceRepository(engine))
    api = FastAPI()
    api.include_router(router)
    c = TestClient(api)
    path = "/v1/private/clients/a/2025"
    writer = PdfWriter()
    writer.add_blank_page(width=240,height=300)
    stream = BytesIO()
    writer.write(stream)

    def login(role, firm="firm"):
        api.dependency_overrides[require_authenticated_principal] = lambda: AuthenticatedPrincipal(
            "user", firm, frozenset({"a","b"}), frozenset({role}))

    def send(role="input", client="a", name="unknown.pdf", blob=stream.getvalue()):
        return c.post(path.replace("/a/",f"/{client}/")+"/intake",data=dict(role=role),
                      files={"file":(name,blob,"application/pdf")})

    assert send().status_code==401
    with patch("taxgram.case_review.get_evidence_ingestion",return_value=service):
        login(TaxGramRole.TAXPAYER)
        assert send("reference").status_code==403
        assert send(client="c").status_code==403
        assert send(blob=b"invalid").status_code==400
        assert send().json()["status"]=="manual"
        assert send(name="renamed.pdf").json()["status"]=="duplicate"
        assert send(client="b").json()["status"]=="manual"
        login(TaxGramRole.PREPARER)
        assert send("reference").status_code==409
        assert len(c.post(path,json={}).json()["documents"])==1
        login(TaxGramRole.REVIEWER)
        assert send().status_code==403
        login(TaxGramRole.PREPARER,"other")
        assert send().json()["status"]=="manual"
    engine.dispose()


def test_marker_and_identity():
    fields={"f2_01[0]":"000-12-3456","f2_02[0]":"00-1234567"}
    assert identity("W-2",fields)==identity("W-2",{k:v.replace("-","") for k,v in fields.items()})
    assert not identity("W-2",{})
    assert not identity("W-2",{"f2_01[0]":"000-12-3456","f2_02[0]":"xx-1234567"})
    assert not signals("1099-INT","CORRECTED",{},["/Off","None"])[1]
    assert signals("1099-INT","CORRECTED",{},["/1"])[1]
    assert signals("Review","Form W-2c",{},[])[0]=="W-2c"


def test_correction_holds_until_reviewed():
    row=dict(revision=1,role="input",form="1099-INT",facts={"2b":{"cents":1300,"box":"1"}},
             digest="one",correction="Correction box marked")
    r=preview("a",{"one":row},{})
    assert next(c for c in r["checks"] if c["line"]=="2b")["candidate_cents"] is None
    assert r["intake"][0]["held"]
    r=preview("a",{"one":row},{"one":"include"})
    assert next(c for c in r["checks"] if c["line"]=="2b")["candidate_cents"]==1300
    assert not r["intake"][0]["held"]


def test_w2c_no_overwrite():
    base=dict(revision=1,role="input",form="W-2",facts={"1a":dict(cents=12345,box="1")},digest="old")
    update=dict(revision=2,role="input",form="W-2c",facts={},digest="new",correction="manual")
    r=preview("a",{"old":base,"new":update},{"new":"include"})
    assert r["checks"][0]["candidate_cents"] is None
    assert r["intake"][0]["manual"]


def test_demo_progression():
    with TestClient(public) as c:
        assert c.post("/v1/private/clients/a/2025/intake").status_code==404
        stages=[c.get("/sample/intake",params=dict(step=i)).json() for i in range(4)]
        assert stages[0]["graph"]==stages[1]["graph"]
        assert [d["graph"]["nodes"]["1040 1a"]["value"] for d in stages]==[5200000,5200000,None,5250000]
        assert stages[2]["intake"][0]["changes"][0]["after"]==5250000
        assert stages[3]["answers"]["1040 1a"]["inputs"]==[2]
        assert not stages[3]["intake"]


def test_pair_explains_both_lines_after_selection():
    c = TestClient(public)
    before = c.get("/sample/review").json()
    after = c.get("/sample/review?omit_original=true&corrected=true").json()
    pair, = after["comparisons"]
    assert before["comparisons"] == [pair]
    assert pair == dict(form="W-2", documents=[1, 2], can_compare_pair=True, fields=[
        dict(line="1a", box="1", amounts=[5200000, 5250000], delta_cents=50000),
        dict(line="25a", box="2", amounts=[510000, 510000], delta_cents=0),
    ])
    assert all(x["status"] == "match" for x in after["checks"])
    for line in ("1a", "25a"):
        assert after["answers"]["1040 " + line]["inputs"] == [2]
        assert after["answers"]["1040 " + line]["references"] == [5]
    assert not c.get("/sample/review?second=true").json()["comparisons"]


def test_unreadable_replacement_box_cannot_match_another_payers_subtotal():
    def source(i, wage, withheld, related=()):
        facts = {"1a": dict(box="1", cents=wage)}
        if withheld is not None:
            facts["25a"] = dict(box="2", cents=withheld)
        return dict(revision=i, role="input", form="W-2", facts=facts, related=related,
                    digest=str(i), filename="private.pdf")

    docs = {str(d["revision"]): d for d in (
        source(1, 10000, 1500), source(2, 11500, None, [1]), source(3, 21000, 3000),
        dict(revision=4, role="reference", form="1040", digest="4",
             facts={"25a": dict(box="25a", cents=3000), "1a": dict(box="1a", cents=32500)})
    )}
    selection = {"1": "exclude", "2": "include", "3": "include"}
    report = preview("demo", docs, selection)
    pair, = report["comparisons"]
    assert pair["documents"] == [1, 2] and not pair["can_compare_pair"]
    assert pair["fields"][1]["delta_cents"] is None
    assert "private.pdf" not in str(pair)
    checks = {c["line"]: c for c in report["checks"]}
    assert checks["1a"]["status"] == "match"
    assert checks["25a"]["status"] == "review"
    assert checks["25a"]["candidate_cents"] is None
    assert any("document #2 for line 25a" in item for item in report["tasks"])
    docs["2"]["facts"]["25a"] = dict(box="2", cents=0)
    report = preview("demo", docs, selection)
    assert report["comparisons"][0]["fields"][1]["delta_cents"] == -1500
    assert next(c for c in report["checks"] if c["line"] == "25a")["status"] == "match"


def test_multiple_accounts_stay_manual_without_replacement_inference():
    docs = {
        str(n): dict(revision=n, digest=str(n), role="input", form="1099-INT",
                     facts={"2b": dict(box="1", cents=n * 100)}, related=list(range(1, n)))
        for n in (1, 2, 3)
    }
    review = preview("sample", docs, {})
    pair, = review["comparisons"]
    assert not pair["can_compare_pair"] and pair["documents"] == [1, 2, 3]
    assert pair["fields"][0]["delta_cents"] is None
    assert next(c for c in review["checks"] if c["line"] == "2b")["candidate_cents"] is None
    chosen = preview("sample", docs, {k: "include" for k in docs})
    assert next(c for c in chosen["checks"] if c["line"] == "2b")["candidate_cents"] == 600


def test_pair_shortcut_defers_dividend_schedule_changes():
    from taxgram.intake import source_comparisons

    docs = [dict(revision=i, role="input", form="1099-DIV", related=[1] if i == 2 else [],
                 facts={"3a": dict(box="1b", cents=100), "3b": dict(box="1a", cents=200)},
                 path={"DIV 2a": 0}) for i in (1, 2)]
    assert source_comparisons(docs)[0]["can_compare_pair"]
    for value in (None, 1000):
        docs[1]["path"]["DIV 2a"] = value
        group, = source_comparisons(docs)
        assert not group["can_compare_pair"] and "Schedule D" in group["manual_reason"]
