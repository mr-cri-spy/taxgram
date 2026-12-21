"""Read-only counterfactuals using a fresh, scoped review each time."""
from copy import deepcopy
from hashlib import sha256
import json

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .atlas import review_graph
from .private_case import preview


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    snapshot: str = Field(pattern=r"^[a-f0-9]{64}$")
    source: str = Field(min_length=1, max_length=64)
    first: int = Field(ge=0, le=99999999999)
    second: int = Field(ge=0, le=99999999999)


FACTS = {"1a":"Wages", "25a":"Federal withholding", "2b":"Taxable interest",
         "3b":"Ordinary dividends", "3a":"Qualified dividends"}
PATHS = {"FORM 1099-B":{"basis":"Cost basis","proceeds":"Sale proceeds"},
         "1099-DIV":{"DIV 2a":"Capital gain distributions"},
         "SCHEDULE K-1":{"1":"Ordinary business income"}}
SUPPORT = {"Gift":"A 11","Property payment":"A 5b","Mortgage interest":"A 8a"}


def catalog(report):
    fields = []
    def add(kind, key, name, value):
        if type(value) is int and 0 <= value <= 99999999999:
            fields.append(dict(id=f"{doc['revision']}/{kind}/{key}", document=doc["revision"],
                               form=doc["form"], label=name, value=value))
    for doc in report["documents"]:
        if doc["role"]!="input" or doc["decision"]=="exclude":
            continue
        for key,name in PATHS.get(doc["form"],{}).items():
            add("path",key,name,doc.get("path",{}).get(key))
        for key,name in FACTS.items():
            if key in doc["facts"]:
                fact=doc["facts"][key]
                add("fact",key,name+" · box "+fact["box"],fact["cents"])
        for i,item in enumerate(doc.get("observations",[])):
            if item["label"] in SUPPORT:
                add("support",str(i),item["label"],item["cents"])
    identity = [report["case"],report["year"],report["graph"]["version"],
                report.get("ledger",{}).get("revision"),report["documents"]]
    return dict(snapshot=sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest(),
                fields=fields)


def investigate(report, scenario):
    active=catalog(report)
    if active["snapshot"]!=scenario.snapshot:
        raise HTTPException(409,"Review changed. Reload before simulating.")
    source=next((s for s in active["fields"] if s["id"]==scenario.source),None)
    if source is None:
        raise HTTPException(422,"Choose an active mapped input")
    _,kind,key=source["id"].split("/")
    base=report["graph"]

    def run(value):
        docs=deepcopy(report["documents"])
        doc=next(d for d in docs if d["revision"]==source["document"])
        if kind=="fact":
            doc["facts"][key]["cents"]=value
        elif kind=="path":
            doc["path"][key]=value
        else:
            doc["observations"][int(key)]["cents"]=value
        result=preview(report["case"],{d["digest"]:d for d in docs},
                       {d["digest"]:d["decision"] for d in docs})
        return review_graph(result)

    left,right=run(scenario.first),run(scenario.second)
    graphs=[base,left,right]
    rows=[]
    for node_id in base["order"]:
        node=base["nodes"][node_id]
        values=[g["nodes"].get(node_id,{}).get("value") for g in graphs]
        if node["kind"] not in ("Return","Schedule","Evidence") or len(set(values))==1:
            continue
        rows.append(dict(line=node_id,values=values,expected=node.get("expected"),
                         inputs=node["upstream"],authority=node.get("authority")))
    income=[(g.get("income") or {}).get("scenario") for g in graphs]
    def flags(g):
        notices = [*g.get("issues", []), *((g.get("income") or {}).get("issues", []))]
        for alert in g["alerts"]:
            name = alert["key"]
            detail = alert["label"]
            if name == detail:
                detail = ("Difference from preparer" if g["nodes"][name]["state"]=="Difference"
                          else alert["action"])
            notices.append(name+" · "+detail)
        return list(dict.fromkeys(notices))

    original=flags(base)
    return dict(source=source, rows=rows, income=income,
                holds=[k for k in base["order"] if base["nodes"][k]["kind"]=="Return"
                       and any(g["nodes"].get(k,{}).get("value") is None for g in graphs)],
                new_flags=[[s for s in flags(g) if s not in original] for g in (left,right)],
                existing=original)
