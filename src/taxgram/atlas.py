"""Typed tax graph projections for the field engine and the authorized review service."""
from graphlib import TopologicalSorter

TYPES = {
    "Evidence": "Fact or declaration provided by a taxpayer or preparer",
    "Document": "Source PDF in this review",
    "Schedule": "Intermediate tax schedule or worksheet line",
    "Return": "Printed Form 1040 line",
    "Parameter": "Value supplied by the annual rule set",
    "Decision": "Treatment requiring additional evidence",
}
LINKS = {"supports": "Document to candidate fact", "feeds": "Input to calculation",
         "checks": "Preparer document to comparison only"}
MEANING = {"Qualified business income deduction": "qbi", "Schedule 1-A deductions": "additional",
           "Total tax": "total-tax", "Qualified overtime deduction": "overtime-deduction",
           "Total additional deductions": "additional-total"}


def project(year, nodes, edges, version):
    index = {n["id"]: n for n in nodes}
    if len(index) != len(nodes):
        raise ValueError("Duplicate object")
    window = dict(valid_from=f"{year}-01-01", valid_until=f"{year+1}-01-01")
    for n in nodes:
        if n["kind"] not in TYPES:
            raise ValueError("Unknown object type")
        n.update(window, upstream=[], downstream=[])
        n["concept"] = MEANING.get(n["label"], n["label"].lower().replace(" ", "-"))
    for edge in edges:
        a,b,rel = edge["from"],edge["to"],edge["relation"]
        if a not in index or b not in index or rel not in LINKS:
            raise ValueError("Unresolved link")
        edge.update(window)
        if rel != "checks":
            index[a]["downstream"].append(b)
            index[b]["upstream"].append(a)
    order = list(TopologicalSorter({k:n["upstream"] for k,n in index.items()}).static_order())
    for key in reversed(order):
        n=index[key]
        n["impact"]=sorted({item for child in n["downstream"] for item in [child,*index[child]["impact"]]})
    return dict(year=year, version=version, types=TYPES, relations=LINKS, nodes=index,
                edges=edges, order=order, unit="USD cents")


def link(a,b,rel="feeds"):
    return {"from":a,"to":b,"relation":rel}


def exercise(snapshot, baseline=None):
    nodes, edges = [], []
    for key, rule in snapshot["nodes"].items():
        kind = ("Evidence" if rule["operation"]=="input" else
                "Parameter" if rule["operation"]=="constant" else
                "Schedule" if key.startswith("S") else "Return")
        decision = key in ("eligible","standard")
        amount=snapshot["values"].get(key)
        prior=baseline["values"].get(key) if baseline else None
        reason=snapshot["blockers"].get(key)
        state=("Conflict" if key in snapshot["conflicts"] else "Missing" if reason and kind=="Evidence"
               else "Blocked" if reason else "Unbound" if amount is None else "Provided" if kind=="Evidence" else "Calculated")
        hit=(snapshot.get("table_hit") or {}) if key=="16" else {}
        band=hit.get("band")
        nodes.append(dict(id=key, kind=kind, label=rule["label"], operation=rule["operation"],
                          locator=rule["locator"], authority=hit.get("source",rule["source"]), state=state,
                          note=reason, value=None if amount is None or decision else amount*100,
                          flag=bool(amount) if decision and amount is not None else None,
                          parameter=rule["parameter"], band=band,
                          alternatives=[v*100 for v in snapshot["conflicts"].get(key,[])],
                          delta=(amount-prior)*100 if None not in (amount,prior) else None))
        edges.extend(link(dep,key) for dep in rule["inputs"])
    graph=project(snapshot["year"],nodes,edges,snapshot["version"])
    graph.update(stage=snapshot["stage"], case=snapshot["case"], scope=snapshot["scope"],
                 executed=snapshot["order"], target=snapshot["target"])
    return graph


def income_review(nodes, edges, report):
    """Check limited income paths without reading tax treatment from the reference."""
    idx={n["id"]:n for n in nodes}
    if not {"1040 7a","1040 8","1040 1a","1040 2b","1040 3b"} <= idx.keys():
        return None
    ref=[d for d in report["documents"] if d["role"]=="reference" and d["form"]=="1040"
         and d.get("decision")!="exclude"]
    expected=ref[0].get("path",{}).get("reference",{}).get("1040 9") if len(ref)==1 and not report.get("copy_hold") else None
    keys=["1040 1a","1040 2b","1040 3b","1040 7a","1040 8"]
    values=[idx[k]["value"] for k in keys]
    missing=[k for k in keys if idx[k]["value"] is None]
    issues=[]
    if idx.get("1040 3a",{}).get("value") is not None and values[2] is not None and idx["1040 3a"]["value"]>values[2]:
        issues.append("Qualified dividends exceed ordinary dividends. Verify the 1099-DIV boxes.")
    for item in report.get("analysis",{}).get("dates",[]):
        if item["source"] != item["reference"]:
            issues.append(f"8949 {item['category']} {item['field']} differs. Check the broker record before accepting 7a.")
    if missing:
        issues.append("Unresolved inputs: "+", ".join(missing))
    scenario=None
    for name,steps in report["analysis"]["paths"].items():
        if name.startswith("Scenario") and steps[-1]["value"] is not None and None not in values[:-1]:
            scenario=sum(values[:-1])+steps[-1]["value"]
    subtotal=None if missing else sum(values)
    explanation=("Line 3a is included in 3b. Confirm lines 1b–1h, 4b, 5b and 6b, plus carryovers "
                 "and all other schedule items. No unverified amount is treated as zero in the final graph.")
    for key,label,inputs in [("Other wages","Other wage amounts",[]),("1040 1z","Total wages",["1040 1a","Other wages"]),
                             ("Other distributions","Taxable IRA, pension and Social Security amounts",[]),
                             ("1040 9","Total income",["1040 1z",*keys[1:],"Other distributions"])]:
        nodes.append(dict(id=key,kind="Return" if inputs else "Decision",label=label,locator=key,
                          state="Blocked" if inputs else "Missing",operation="Sum" if inputs else "Confirm omitted amounts",
                          authority="https://www.irs.gov/pub/irs-prior/f1040--2025.pdf#page=1",
                          expected=expected if key=="1040 9" else None,value=None,
                          note=explanation if key=="1040 9" else "Confirm amounts or explicit non-applicability."))
        edges.extend(link(dep,key) for dep in inputs)
    if expected is not None:
        edges.append(link("doc-"+str(ref[0]["revision"]),"1040 9","checks"))
    return dict(subtotal=subtotal,scenario=scenario,reference=expected,issues=issues,note=explanation)


def review_graph(report):
    """Build only inside the selected case. Never read filenames or global state."""
    nodes, edges=[], []
    for doc in report["documents"]:
        k="doc-"+str(doc["revision"])
        nodes.append(dict(id=k,kind="Document",label=doc["form"],locator=f"Document #{doc['revision']}",
                          state=doc.get("decision","pending"),operation=doc["role"],value=None))
    for row in report["checks"]:
        k="1040 "+row["line"]
        nodes.append(dict(id=k,kind="Return",label={"1a":"Wages","2b":"Taxable interest","3a":"Qualified dividends",
                         "3b":"Ordinary dividends","25a":"W-2 withholding"}[row["line"]],locator=k,
                         state=row["status"],operation="Selected box sum",value=row["candidate_cents"],
                         expected=row["expected_cents"],authority=row["authority"]))
        for edge in row["edges"]:
            doc="doc-"+str(edge["recorded_revision"])
            fact=doc+"-"+k
            val=next(d["facts"][row["line"]]["cents"] for d in report["documents"]
                     if d["revision"]==edge["recorded_revision"])
            nodes.append(dict(id=fact,kind="Evidence",label="Box "+edge["box"],locator=doc,
                              operation="Extracted candidate",state="Review",value=val))
            edges.extend([link(doc,fact,"supports"),link(fact,k)])
        edges.extend(link("doc-"+str(n),k,"checks") for n in row["references"])
    analysis=report.get("analysis",{})
    for path,rows in analysis.get("paths",{}).items():
        if path.startswith("Scenario"):
            continue
        for row in rows:
            k=row["key"]
            kind=("Decision" if k=="Allowed rental" else "Evidence" if "sources" in row else
                  "Return" if k.startswith("1040") else "Schedule")
            nodes.append(dict(id=k,kind=kind,label=k,locator=path,authority=row.get("authority"),
                              operation="Sum of signed inputs" if row.get("dependencies") else "Source review",
                              value=row["value"],expected=row.get("expected"),
                              state="Blocked" if row["value"] is None else "Difference"
                              if row.get("expected") not in (None,row["value"]) else "Candidate"))
            edges.extend(link(dep,k) for dep in row.get("dependencies",[]))
            edges.extend(link("doc-"+str(n),k,"supports") for n in row.get("sources",[]))
            if row.get("reference_id"):
                edges.append(link("doc-"+str(row["reference_id"]),k,"checks"))
    if any(n["id"]=="Allowed rental" for n in nodes):
        nodes.append(dict(id="K1 2",kind="Evidence",label="Rental activity",locator="K-1 box 2",
                          state="Review",operation="Separate activity",value=analysis.get("rental")))
        edges.append(link("K1 2","Allowed rental"))
        edges.extend(link("doc-"+str(d["revision"]),"K1 2","supports") for d in report["documents"]
                     if d["role"]=="input" and d.get("decision")!="exclude" and d["form"]=="SCHEDULE K-1")
    for row in report.get("support",[]):
        k = row["target"]
        state = "Blocked" if row["difference"] is None else "Difference" if row["difference"] else "Candidate"
        nodes.append(dict(id=k,kind="Schedule",label=row["label"],locator="Schedule "+k,
                          state=state,operation="Selected evidence subtotal",value=row["candidate"],
                          expected=row["expected"],authority="https://www.irs.gov/pub/irs-prior/f1040sa--2025.pdf",
                          note="Compare selected documents. Verify eligibility and completeness before use."))
        edges.extend(link("doc-"+str(n),k,"supports") for n in row["sources"])
        edges.extend(link("doc-"+str(n),k,"checks") for n in row["references"])
    income=income_review(nodes,edges,report)
    graph=project(2025,nodes,edges,"2025.review.3")
    graph["income"]=income
    graph["alerts"]=[]
    for date in analysis.get("dates",[]):
        if date["source"]!=date["reference"]:
            key="8949 "+date["category"]
            if key in graph["nodes"]:
                graph["alerts"].append(dict(key=key,label=date["field"]+" date mismatch",
                       affects=graph["nodes"][key]["impact"],action="Verify broker confirmation"))
    for key,n in graph["nodes"].items():
        if n["state"] in ("Difference","difference","review") or n["kind"]=="Decision":
            graph["alerts"].append(dict(key=key,label=n["label"],affects=n["impact"],
                                        action=n.get("note") or "Verify the underlying evidence"))
    graph.update(stage="review",case=report["case"],scope="Review only. Confirm all evidence before use.",
                 issues=analysis.get("issues",[])+report.get("tasks",[]),dates=analysis.get("dates",[]))
    return graph
