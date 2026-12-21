from graphlib import CycleError
import pytest
from fastapi.testclient import TestClient
from taxgram.atlas import project, link
from taxgram.exercise_server import app, sample_schedules
from taxgram.field_lab import atlas


def test_unbound_and_impact():
    for y, final in [(2025,"24"),(2026,"24a")]:
        a=atlas(y)
        assert not a["executed"] and not a["case"]
        assert all(n["value"] is None for n in a["nodes"].values())
        assert atlas(y,"bound")["nodes"]["15"]["value"] is None
        impact=a["nodes"]["interest"]["impact"]
        assert final in impact and "1a" not in impact
        c=atlas(y,"run","correction")
        assert c["nodes"][final]["delta"] == -600
        assert c["nodes"]["1a"]["delta"] == 0
        assert c["nodes"]["interest"]["delta"] == -5000
        assert all(e["valid_until"]==f"{y+1}-01-01" for e in c["edges"])
        for s in ("missing","conflict"):
            blocked=atlas(y,"run",s)
            assert blocked["nodes"][final]["state"]=="Blocked"
            assert blocked["nodes"]["1a"]["value"]==6000000
    assert atlas(2025)["nodes"]["13b"]["concept"] == atlas(2026)["nodes"]["13a"]["concept"]


def test_checks_are_not_inputs():
    g=sample_schedules()["graph"]
    n=g["nodes"]
    assert n["1040 8"]["value"] is None
    assert n["1040 7a"]["value"]==375000
    assert "1040 8" in n["K1 2"]["impact"]
    assert not n["doc-10"]["impact"]
    assert "doc-10" not in n["1040 7a"]["upstream"]
    assert "1040 7a" in n["doc-1"]["impact"]
    assert "1040 8" not in n["doc-1"]["impact"]


def test_invalid_graph():
    nodes=[dict(id="a",label="x",kind="Return")]
    with pytest.raises(CycleError):
        project(2025,nodes,[link("a","a")],"test")
    with pytest.raises(ValueError):
        project(2025,nodes,[link("a","unknown")],"test")


def test_graph_routes():
    c=TestClient(app)
    assert c.get("/v1/exercise/atlas/2025?stage=run").json()["nodes"]["24"]["value"]==489500
    assert c.get("/v1/exercise/atlas/2028").status_code==404
    assert c.get("/v1/exercise/atlas/2025?scenario=private").status_code==422
    assert c.get("/v1/private/clients").status_code==404


def test_table_pages_and_boundaries():
    from taxgram.single_tables import TABLES
    from taxgram.field_lab import Timeline, sandbox
    for y,standard,top,page in [(2025,15750,16909,79),(2026,16100,16707,13)]:
        rows=TABLES[y]
        assert len(rows)==2062
        assert rows[0][:3]==(0,5,0) and rows[-1][1:]==(100000,top,page)
        assert all(a[1]==b[0] for a,b in zip(rows,rows[1:]))
        for income in (0,5,25,1000,42000,99999,100000):
            t=Timeline(effective=f"{y}-12-31",revision=1,revisions=[
                dict(wages=income+standard,interest=0,premium=0,confirmed=True)])
            run=sandbox(y,t)
            if income==100000:
                assert run["status"]=="blocked"
            else:
                lo,hi,tax=run["table_hit"]["band"]
                assert lo<=income<hi and run["values"]["16"]==tax


def test_new_case_graph_revisions():
    c=TestClient(app)
    original=dict(wages=80000,interest=300,premium=0,confirmed=True)
    body=dict(effective="2025-12-31", revision=2, revisions=[original,dict(original,interest=600)])
    path="/v1/exercise/sandbox/2025"
    g=c.post(path,json=body).json()["graph"]
    assert g["nodes"]["15"]["delta"]==30000
    assert g["nodes"]["24"]["delta"]>0
    assert g["nodes"]["16"]["authority"].endswith("#page=75")
    blank=c.post(path,json=dict(body,revision=0,revisions=[])).json()["graph"]
    assert blank["nodes"]["24"]["value"] is None
    assert blank["nodes"]["wages"]["state"]=="Missing"
