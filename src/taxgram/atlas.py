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
    graph=project(2025,nodes,edges,"2025.review.1")
    graph.update(stage="review",case=report["case"],scope="Review only. Confirm all evidence before use.",
                 issues=analysis.get("issues",[])+report.get("tasks",[]),dates=analysis.get("dates",[]))
    return graph
