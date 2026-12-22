"""Whole-document decisions must survive trace, ledger and comparison boundaries."""
from copy import deepcopy
from itertools import product
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from taxgram.atlas import review_graph
from taxgram.exercise_server import app
from taxgram.private_case import preview
from taxgram.review_ledger import events, journal


def test_synthetic_reconciliation_holds_and_explains_both_lines():
    with TestClient(app) as c:
        path = "/sample/reconcile"
        original = c.get(path).json()
        group, = original["reconciliation"]
        assert group["documents"] == [1, 2, 3, 4]
        assert [(p["signal"], p["documents"]) for p in group["pairs"]] == [
            ("duplicate", [1, 2]), ("correction", [1, 3]), ("correction", [2, 3])]
        for choices in ("pppp", "iiii", "iiei", "ieii", "edii", "eipi"):
            data = c.get(path, params={"choices": choices}).json()
            for key in ("1040 1a", "1040 25a"):
                assert data["graph"]["nodes"][key]["value"] is None
            assert data["graph"]["nodes"]["1040 2b"]["value"] == 31000
        data = c.get(path + "?choices=eeii").json()
        assert all(check["status"] == "match" for check in data["checks"])
        for key, amount in (("1040 1a", 6450000), ("1040 25a", 600000)):
            assert data["graph"]["nodes"][key]["value"] == amount
            assert data["answers"][key]["inputs"] == [3, 4]
            assert data["answers"][key]["references"] == [7]
        wrong = c.get(path + "?choices=ieei").json()
        assert wrong["checks"][0]["status"] == "difference"
        assert wrong["checks"][0]["candidate_cents"] == 6400000
        assert c.get(path + "?choices=xxxx").status_code == 422
        assert c.post(path, json={"documents": []}).status_code == 405
        assert c.post("/v1/private/clients/a/2025", json={}).status_code == 404
        assert original == c.get(path).json()


def interest(n, amount=12345, **extra):
    return dict(revision=n, digest=str(n), form="1099-INT", role="input",
                facts={"2b": dict(box="1", cents=amount)}, **extra)


def test_all_duplicate_combinations_and_zero():
    for value in (0, 12345):
        docs = {"1": interest(1, value), "2": interest(2, value, related=[1])}
        for a, b in product(("include", "exclude", "pending", "distinct"), repeat=2):
            data = preview("x", docs, {"1": a, "2": b})
            pair, = data["reconciliation"][0]["pairs"]
            assert pair["linked"] and pair["signal"] == "duplicate"
            expected = None
            if "pending" not in (a, b):
                if a == b == "distinct":
                    expected = 2 * value
                elif (a == "exclude") != (b == "exclude"):
                    expected = value
            assert data["checks"][1]["candidate_cents"] == expected


def test_equal_amounts_with_different_known_payers_and_unknown_scan():
    docs = {"1": interest(1, identity_known=True), "2": interest(2, identity_known=True)}
    selection = {"1": "include", "2": "include"}
    assert preview("x", docs, selection)["checks"][1]["candidate_cents"] == 24690
    docs["2"].pop("identity_known")
    docs["2"]["scan"] = dict(revision=1, decision="verified")
    data = preview("x", docs, selection)
    assert data["checks"][1]["candidate_cents"] is None
    assert not data["reconciliation"][0]["pairs"][0]["linked"]
    docs["2"]["facts"]["2b"]["cents"] = 100
    docs["1"]["correction"] = "Correction box marked"
    assert preview("x", docs, selection)["checks"][1]["candidate_cents"] is None


def test_unsupported_partial_box_cannot_match_another_source():
    docs = {"1": interest(1), "2": interest(2)}
    docs["2"]["facts"] = {}
    result = preview("x", docs, {"1": "include", "2": "include"})
    assert result["checks"][1]["candidate_cents"] is None
    assert result["reconciliation"][0]["blocked"] == ["2b"]


def test_disjoint_returns_cannot_supply_a_hybrid_comparison():
    docs = {"1": interest(1)}
    for n, line in ((2, "2b"), (3, "1a")):
        docs[str(n)] = dict(revision=n, digest=str(n), role="reference", form="1040",
                            facts={line: dict(box=line, cents=12345)})
    result = preview("x", docs, {"2": "include", "3": "include"})
    assert result["copy_hold"]
    assert all(c["expected_cents"] is None for c in result["checks"])
    assert result["checks"][1]["candidate_cents"] == 12345
    result = preview("x", docs, {"2": "include", "3": "exclude"})
    assert result["checks"][1]["status"] == "match"
    assert result["checks"][0]["expected_cents"] is None


def test_dividend_conflict_stops_schedule_d():
    report = TestClient(app).get("/sample/schedules").json()
    docs = {d["digest"]: d for d in report["documents"]}
    docs["copy"] = dict(deepcopy(docs["3"]), digest="copy", revision=15, related=[3])
    selection = {k: "include" for k in docs}
    data = preview("x", docs, selection)
    assert review_graph(data)["nodes"]["1040 7a"]["value"] is None
    selection["3"] = selection["copy"] = "distinct"
    data = preview("x", docs, selection)
    assert review_graph(data)["nodes"]["1040 7a"]["value"] == 400000


def test_new_ocr_revision_expires_confirmations_without_erasing_history():
    engine = create_engine("sqlite://")
    events.create(engine)
    reviewer = SimpleNamespace(tenant_id="f", subject_id="r")
    docs = {"1": interest(1), "2": interest(2, scan=dict(revision=1))}
    def read(save=None):
        return journal(engine, reviewer, "c", docs, save)
    save = SimpleNamespace(snapshot=read()["snapshot"], revision=0, reason="Two accounts",
                           decisions={"1": "distinct", "2": "distinct"})
    assert read(save)["selections"] == save.decisions
    docs["2"]["scan"]["revision"] += 1
    new = read()
    assert new["evidence_changed"] and set(new["selections"].values()) == {"pending"}
    assert new["history"][0]["changes"][0]["current"] == "distinct"
    save.revision = 1
    with pytest.raises(HTTPException) as stale:
        read(save)
    assert stale.value.status_code == 409
    save.snapshot = new["snapshot"]
    save.decisions = {"1": "include"}
    assert read(save)["selections"] == {"1": "include", "2": "pending"}
    assert not journal(engine, reviewer, "other", docs)["selections"]
    engine.dispose()
