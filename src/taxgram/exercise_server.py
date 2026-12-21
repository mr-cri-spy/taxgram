"""Isolated exercise deployment with no document or account routes."""
from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from .field_lab import router, inspect_field
from .investigation import Scenario, catalog, investigate
from .answers import answer_book

app = FastAPI(title="TaxGram | Synthetic Form 1040")
app.include_router(router)


@app.get("/atlas.html", include_in_schema=False)
@app.get("/", include_in_schema=False)
def atlas_home() -> FileResponse:
    return FileResponse("atlas.html", headers={"Cache-Control": "no-store"})


@app.get("/trace.html", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse("trace.html", headers={"Cache-Control": "no-store"})


@app.get("/health")
def health() -> dict:
    checks = [inspect_field(y, "run")["values"][k] == v for y, k, v in
              [(2025, "24", 4895), (2026, "24a", 4843)]]
    if not all(checks):
        raise RuntimeError("Exercise self-check failed")
    return {"status": "ok", "scope": "synthetic-only", "years": [2025, 2026]}


@app.get("/clients.html", include_in_schema=False)
def sample_alias():
    from fastapi.responses import RedirectResponse
    return RedirectResponse("/sample")


@app.get("/sample", include_in_schema=False)
def sample_page() -> FileResponse:
    return FileResponse("clients.html", headers={"Cache-Control": "no-store"})


@app.get("/sample/review")
def sample_review(second: bool = False, original: bool = False, corrected: bool = False,
                  omit_original: bool = False, omit_corrected: bool = False):
    """Two fictitious clients. No files or client identifiers accepted."""
    from .private_case import preview
    records = {}
    decisions = {}
    rows = [
        ("W-2", "Original wages", {"1a": ("1", 52000), "25a": ("2", 5100)}),
        ("W-2", "Corrected wages", {"1a": ("1", 52500), "25a": ("2", 5100)}),
        ("1099-INT", "Bank interest", {"2b": ("1", 310)}),
        ("1099-DIV", "Dividend statement", {"3a": ("1b", 200), "3b": ("1a", 360)}),
        ("1040", "Preparer copy", {k: (k, v) for k, v in
                                 zip(("1a","25a","2b","3a","3b"), (52500,5100,310,200,360))}),
    ]
    for i, (form, filename, values) in enumerate([] if second else rows, 1):
        key = f"demo{i}"
        records[key] = dict(revision=i, digest=key, role="reference" if i == 5 else "input",
                            form=form, filename=filename, recorded_at="Synthetic",
                            facts={k: dict(box=b, cents=v*100) for k,(b,v) in values.items()})
        if i <= 2:
            if (omit_original, omit_corrected)[i-1]:
                decisions[key] = "exclude"
            elif (original, corrected)[i-1]:
                decisions[key] = "include"
    from .atlas import review_graph
    if not second:
        records["demo2"]["related"]=[1]
    report = preview("Sample B" if second else "Sample A", records, decisions)
    report["graph"] = review_graph(report)
    report["answers"] = answer_book(report)
    return report


@app.get("/sample/schedules")
def sample_schedules(revised: bool = False, support: bool = False):
    """Fictional two-lot exercise with a date difference and an unresolved rental loss."""
    from .private_case import preview
    rows = [
        ("FORM 1099-B", dict(code="A", acquired="2025-01-09", sold="2025-08-12",
                             proceeds=670000, basis=550000, supported=True)),
        ("FORM 1099-B", dict(code="D", acquired="2022-04-06", sold="2025-10-15",
                             proceeds=910000, basis=680000, supported=True)),
        ("1099-DIV", {"DIV 2a":25000}),
        ("SCHEDULE K-1", {"1":3200000,"2":0,"3":0,"4a":600000,"4b":0,"4c":600000}),
        ("SCHEDULE K-1", {"1":0,"2":-370000,"3":0,"4a":0,"4b":0,"4c":0}),
        ("FORM 8949", dict(reference={"8949 A":120000,"8949 D":230000},
                           dates={"A":["2025-01-09","2025-08-11",670000,550000],
                                  "D":["2022-04-06","2025-10-15",910000,680000]})),
        ("SCHEDULE D", dict(reference={"D 1b":120000,"D 7":120000,"D 8b":230000,
                                       "D 13":25000,"D 15":255000,"D 16":375000})),
        ("SCHEDULE E", dict(reference={"E 30":3800000,"E 32":3800000,"E 41":3800000})),
        ("SCHEDULE 1", dict(reference={"Sch 1 5":3800000,"Sch 1 10":3800000})),
        ("1040", dict(reference={"1040 7a":375000,"1040 8":3800000,"1040 9":9660000})),
    ]
    records = {str(i):dict(revision=i,digest=str(i),form=form,filename=form,role="input" if i<=5 else "reference",
                           facts={},path=path) for i,(form,path) in enumerate(rows,1)}
    records["11"]=dict(revision=11,digest="11",form="W-2",filename="Wage statement",
                       role="input",facts={"1a":dict(box="1",cents=5400000),"25a":dict(box="2",cents=630000)})
    records["12"]=dict(revision=12,digest="12",form="1099-INT",filename="Bank interest",
                       role="input",facts={"2b":dict(box="1",cents=25000)})
    records["3"]["facts"]={"3a":dict(box="1b",cents=35000),"3b":dict(box="1a",cents=60000)}
    records["10"]["facts"]={k:dict(box=k,cents=v) for k,v in
                           zip(("1a","25a","2b","3a","3b"),(5400000,630000,25000,35000,60000))}
    decisions = {key:"include" for key in records}
    if revised:
        from copy import deepcopy
        updated = deepcopy(records["6"])
        updated.update(revision=13, digest="13", filename="Revised Form 8949")
        updated["path"]["dates"]["A"][1] = "2025-08-12"
        records["13"] = updated
        decisions.update({"6":"exclude", "13":"include"})
    if support:
        from .private_case import supplement
        examples = [
            ("Contribution","input",{}, "OFFICIAL DONATION RECEIPT Donation Date: May 1, 2025 Donation Amount $450.00"),
            ("Property tax","input",{}, "PROPERTY TAX STATEMENT Tax Year: 2025 Amount Paid Method Confirmation "
             "01/15/2026 ✓ PAID 11/12/2025 $3,175.00"),
            ("FORM 1098","input",{"f2_1[0]":"2025","f2_11[0]":"9800"}, "Mortgage Interest Statement"),
            ("SCHEDULE A","reference",{"f1_8[0]":"3175","f1_15[0]":"9800","f1_23[0]":"650"},
             "SCHEDULE A Itemized Deductions 2025"),
        ]
        for n,(form,role,fields,text) in enumerate(examples,len(records)+1):
            records[str(n)] = dict(revision=n,digest=str(n),form=form,filename=form,role=role,
                                   facts={},observations=supplement(form,role,fields,[text]))
            decisions[str(n)] = "include"
        records["10"]["observations"]=[dict(label="1040 line 37",cents=180000,page=2,locator="f2_35")]
        for form,info in [
            ("1040-V",dict(observations=[dict(label="Voucher amount",cents=195000,page=1,locator="Dollars")])),
            ("FORM 8867",dict(checklist=dict(year_verified=False,claims=["CTC/ACTC/ODC"],certification="Yes"))),
        ]:
            n=len(records)+1
            records[str(n)]=dict(revision=n,digest=str(n),form=form,filename=form,role="reference",facts={},**info)
            decisions[str(n)]="include"
    report = preview("Schedules", records, decisions)
    report["revised"] = revised

    from .atlas import review_graph
    report["graph"] = review_graph(report)
    report["lab"] = catalog(report)
    report["answers"] = answer_book(report)
    return report


@app.post("/sample/investigate")
def sample_impact(scenario: Scenario, revised: bool = False):
    return investigate(sample_schedules(revised=revised, support=True), scenario)


@app.get("/sample/firm")
def sample_firm(revised: bool = False, corrected: bool = False):
    from .operations import summarize
    return [summarize(r) for r in (sample_schedules(revised,True),
            sample_review(corrected=corrected,omit_original=corrected),sample_review(second=True))]

@app.get("/sample/intake")
def intake_walkthrough(step: int = 0):
    from .private_case import preview
    from .atlas import review_graph
    if step not in range(4):
        from fastapi import HTTPException
        raise HTTPException(422,"Unknown intake stage")
    source=sample_review()["documents"]
    records={d["digest"]:d for d in source if step>=2 or d["revision"]!=2}
    decisions={"demo1":"exclude","demo2":"include"} if step==3 else {}
    report=preview("Sample A",records,decisions)
    report["graph"]=review_graph(report)
    report["answers"]=answer_book(report)
    report["step"]=step
    return report


@app.get("/portal",include_in_schema=False)
def portal_example():
    return FileResponse("portal.html",headers={"Cache-Control":"no-store"})


@app.get("/sample/gaps")
def gap_walkthrough(step: int = 0):
    """Stateless interest example. Each step rebuilds evidence from fictional inputs."""
    from fastapi import HTTPException
    from .atlas import review_graph
    from .operations import evidence_gaps
    from .private_case import preview

    if step not in range(5):
        raise HTTPException(422, "Unknown review step")
    source = sample_review()["documents"]
    records = {}
    for doc in source:
        if doc["revision"] in (1, 3):
            continue
        doc["related"] = []
        records[doc["digest"]] = doc
    if step >= 2:
        records["interest"] = dict(
            revision=6, digest="interest", filename="Bank statement", role="input",
            form="1099-INT", recorded_at="Synthetic",
            facts={"2b": dict(box="1", cents=28000 if step == 2 else 31000)},
        )
    report = preview("Missing evidence", records, {})
    states = [None, "Requested", "Submitted", "Submitted", "Accepted"]
    requests = {"interest": dict(state=states[step], documents=[6] if step >= 2 else [])}
    report["gaps"] = evidence_gaps(report, requests)
    report["gap_step"] = step
    report["graph"] = review_graph(report)
    report["answers"] = answer_book(report)
    return report


@app.get("/sample/scan")
def sample_scan(confirmed: bool = False):
    """Only the built-in image can be recognized here. Never accept uploaded content."""
    from fastapi import HTTPException
    from .atlas import review_graph
    from .private_case import preview
    from .scan import ScanUnavailable, verified_facts
    from .scan_sample import example

    try:
        scan = example()
    except ScanUnavailable as exc:
        raise HTTPException(503, "Sample recognition unavailable") from exc
    facts = {}
    if confirmed and scan["ready"] and scan["form"] == "W-2":
        facts = verified_facts(scan, {f["line"]: f["cents"] for f in scan["fields"]})
    records = {
        "scan": dict(revision=1, digest="scan", role="input", filename="Sample wage scan",
                     recorded_at="Synthetic", form=scan["form"] or "Review", facts=facts),
        "copy": dict(revision=2, digest="copy", role="reference", filename="Preparer copy",
                     recorded_at="Synthetic", form="1040",
                     facts={"1a": dict(box="1a", cents=5250000), "25a": dict(box="25a", cents=510000)})
    }
    report = preview("Scan review", records, {})
    report["scan_example"] = dict(**scan, verified=bool(facts))
    report["graph"] = review_graph(report)
    report["answers"] = answer_book(report)
    return report


@app.get("/sample/reconcile")
def sample_reconcile(choices: str = Query(default="pppp", pattern="^[pied]{4}$")):
    """Four fixed synthetic wage statements. Only the preview choices can change."""
    from .atlas import review_graph
    from .private_case import preview

    rows = [
        ("Harbor · Original", 52000, 5100, []),
        ("Harbor · Second export", 52000, 5100, [1]),
        ("Harbor · Revised statement", 52500, 5100, [1, 2]),
        ("Juniper · Second employer", 12000, 900, []),
    ]
    records, decisions = {}, {}
    for n, (name, pay, tax, prior) in enumerate(rows, 1):
        key = f"wage{n}"
        records[key] = dict(revision=n, digest=key, filename=name, role="input", form="W-2",
                            recorded_at="Synthetic", related=prior, identity_known=True,
                            correction="Correction heading" if n == 3 else None,
                            facts={"1a": dict(box="1", cents=pay * 100),
                                   "25a": dict(box="2", cents=tax * 100)})
        decisions[key] = dict(p="pending", i="include", e="exclude", d="distinct")[choices[n-1]]
    for n, doc in enumerate(sample_review()["documents"][2:], 5):
        key = f"other{n}"
        records[key] = dict(doc, revision=n, digest=key)
    records["other7"]["facts"]["1a"]["cents"] = 6450000
    records["other7"]["facts"]["25a"]["cents"] = 600000
    report = preview("Reconciliation", records, decisions)
    report["graph"] = review_graph(report)
    report["answers"] = answer_book(report)
    return report
