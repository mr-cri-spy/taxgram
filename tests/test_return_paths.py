from taxgram.exercise_server import sample_schedules
from taxgram.return_paths import analyze, parse_path, amount


def test_checkpoints_and_dates():
    result = sample_schedules()["analysis"]
    assert sum(d["source"]!=d["reference"] for d in result["dates"])==1
    capital, partnership, scenario = result["paths"].values()
    assert capital[-1]["value"] == 375000
    assert partnership[-1]["value"] is None
    assert scenario[-1]["value"] == 3800000
    assert result["rental"] == -370000


def test_reference_never_enters_calculation():
    docs = sample_schedules()["documents"]
    next(d for d in docs if d["form"]=="1040")["path"]["reference"]["1040 7a"]=1
    result = analyze(docs)["paths"]["Capital gains"][-1]
    assert result["expected"] == 1 and result["value"] == 375000
    only = analyze(docs[:5])["paths"]["Capital gains"][-1]
    assert only["expected"] is None and only["value"] == 375000
    docs[0]["path"]["basis"]=None
    assert analyze(docs)["paths"]["Capital gains"][-1]["value"] is None


def test_limited_scope_and_conflict():
    docs = sample_schedules()["documents"]
    docs[3]["decision"]="pending"
    assert analyze(docs)["paths"]["Partnership income"][3]["value"] is None
    docs[3]["decision"]="include"
    docs[4]["path"]["2"]=0
    assert analyze(docs)["paths"]["Partnership income"][-1]["value"] == 3800000
    docs[3]["path"]["4c"]=0
    assert analyze(docs)["paths"]["Partnership income"][-1]["value"] is None
    docs[0]["path"]["supported"]=False
    assert analyze(docs)["paths"]["Capital gains"][-1]["value"] is None


def test_lot_parser():
    fields={"f2_15[0]":"A","f2_17[0]":"01/02/2025","f2_18[0]":"02/01/2025",
            "c2_9[0]":"/1","c2_4[0]":"/1","c2_4[1]":"/Off","f2_19[0]":"12,100.50",
            "f2_20[0]":"4,700.00"}
    def run():
        return parse_path("FORM 1099-B","input",fields,"2025")
    assert run()["supported"] and run()["proceeds"]==1210050
    fields["f2_22[0]"]="60"
    assert not run()["supported"]
    fields["f2_22[0]"]="0"
    fields["f2_18[0]"]="02/01/2026"
    assert not run()["supported"]
    assert amount("(120.05)")==-12005 and amount("1,0") is None


def test_income_scenario_is_independent_and_blocked():
    from taxgram.atlas import review_graph
    report = sample_schedules()
    graph = report["graph"]
    assert graph["income"]["scenario"] == 9660000
    assert graph["nodes"]["1040 9"]["value"] is None
    assert {"1040 7a","1040 9"} <= set(graph["nodes"]["8949 A"]["impact"])
    assert "1040 9" in graph["nodes"]["Allowed rental"]["impact"]
    next(d for d in report["documents"] if d["form"]=="1040")["path"]["reference"]["1040 9"]=50
    next(c for c in report["checks"] if c["line"]=="3a")["candidate_cents"]=100
    revised = review_graph(report)["income"]
    assert revised["scenario"]==9660000 and revised["reference"]==50
    next(c for c in report["checks"] if c["line"]=="2b")["candidate_cents"]=None
    assert review_graph(report)["income"]["scenario"] is None
