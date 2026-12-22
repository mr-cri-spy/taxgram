"""2025 review-only paths. Reference amounts never participate in graph evaluation."""
import re
from datetime import datetime
from decimal import Decimal

# Target, dependencies, supporting form, PDF page. Order is validated by recursive traversal.
RULES = {
    "8949 A": (["A proceeds", "A negative basis"], "f8949", 1),
    "8949 D": (["D proceeds", "D negative basis"], "f8949", 2),
    "D 1b": (["8949 A"], "f1040sd", 1),
    "D 7": (["D 1b"], "f1040sd", 1),
    "D 8b": (["8949 D"], "f1040sd", 1),
    "D 13": (["DIV 2a"], "f1040sd", 1),
    "D 15": (["D 8b", "D 13"], "f1040sd", 1),
    "D 16": (["D 7", "D 15"], "f1040sd", 2),
    "1040 7a": (["D 16"], "f1040", 1),
    "E 28": (["K1 1", "K1 4c"], "f1040se", 2),
    "E 30": (["E 28"], "f1040se", 2),
    "E 32": (["E 30", "Allowed rental"], "f1040se", 2),
    "E 41": (["E 32"], "f1040se", 2),
    "Sch 1 5": (["E 41"], "f1040s1", 1),
    "Sch 1 10": (["Sch 1 5"], "f1040s1", 1),
    "1040 8": (["Sch 1 10"], "f1040", 1),
}
REF = {
    "FORM 8949": {"8949 A":"f1_95", "8949 D":"f2_95"},
    "SCHEDULE D": dict(zip(["D 1b","D 7","D 8b","D 13","D 15","D 16"],
                           ["f1_10","f1_22","f1_30","f1_41","f1_43","f2_1"])),
    "SCHEDULE E": {"E 30":"f2_45","E 32":"f2_47","E 41":"f2_78"},
    "SCHEDULE 1": {"Sch 1 5":"f1_09","Sch 1 10":"f1_38"},
    "1040": {"1040 7a":"f1_70","1040 8":"f1_72","1040 9":"f1_73"},
    "FORM 8582": {"8582 1b":"f1_04","8582 6":"f1_14"},
}


def amount(raw):
    s = str(raw).strip()
    if s.startswith("(") and s.endswith(")"):
        s = "-" + s[1:-1]
    if not re.fullmatch(r"-?(?:\d{1,3}(?:,\d{3})+|\d{1,12})(?:\.\d{1,2})?", s):
        return None
    return int(Decimal(s.replace(",", "")) * 100)


def parse_date(raw):
    try:
        return datetime.strptime(str(raw), "%m/%d/%Y").date().isoformat()
    except ValueError:
        return None


def parse_path(kind, role, fields, text):
    def field(k):
        return fields.get(k + "[0]")

    def money(k):
        return amount(field(k))

    if role == "reference" and kind in REF and "2025" in text:
        ref = {line:money(slot) for line,slot in REF[kind].items()}
        dates = {}
        if kind == "FORM 8949":
            for i, code in enumerate("AD", 1):
                if field(f"c{i}_1") == "/1":
                    dates[code] = [parse_date(field(f"f{i}_04")), parse_date(field(f"f{i}_05")),
                                   money(f"f{i}_06"), money(f"f{i}_07")]
        return dict(reference=ref, dates=dates)
    if role != "input":
        return {}
    if kind == "1099-DIV" and str(field("f2_1")) == "2025":
        return {"DIV 2a":money("f2_11")}
    if kind == "FORM 1099-B" and "2025" in text:
        code = str(field("f2_15"))
        start, end = parse_date(field("f2_17")), parse_date(field("f2_18"))
        valid = bool(start and end and start < end and end.startswith("2025-"))
        if valid:
            anniversary = "2025-02-28" if start == "2024-02-29" else str(int(start[:4])+1)+start[4:]
            valid = code == ("D" if end > anniversary else "A")
        valid = valid and field("c2_9") == "/1" and field("c2_4") == ("/1" if code=="A" else "/Off")
        valid = valid and fields.get("c2_4[1]") == ("/2" if code=="D" else "/Off")
        valid = valid and all(field(k) in (None,"") or money(k)==0 for k in ("f2_21","f2_22"))
        valid = valid and all(field(k) in (None,"/Off") for k in ("c2_1","c2_6","c2_8"))
        valid = valid and fields.get("c2_4[2]") in (None,"/Off")
        return dict(code=code if code in ("A","D") else "unknown", acquired=start, sold=end,
                    proceeds=money("f2_19"), basis=money("f2_20"), supported=bool(valid))
    if kind == "SCHEDULE K-1" and "1065" in text and str(field("f1_3")) == "2025":
        return {box:money(f"f1_{i}") for i,box in enumerate(("1","2","3","4a","4b","4c"),34)}
    return {}


def analyze(docs):
    sources = [d for d in docs if d["role"]=="input"]
    refs = [d for d in docs if d["role"]=="reference"]
    trades = [d for d in sources if d["form"]=="FORM 1099-B"]
    k1s = [d for d in sources if d["form"]=="SCHEDULE K-1"]
    if not trades and not k1s:
        return {}
    issues, inputs, origins, comparisons = [], {}, {}, []
    def put(key, value, group):
        inputs[key] = value
        origins[key] = [d["revision"] for d in group]

    def expected(key):
        rows = [(d["revision"],d["path"]["reference"][key]) for d in refs
                if key in d.get("path",{}).get("reference",{})]
        if len(rows)>1:
            issues.append(f"{key} has multiple reference documents.")
        return rows[0] if len(rows)==1 else (None,None)

    if trades:
        issues.append("Confirm complete sales, adjustments, other capital items and loss carryovers. Only covered A and D sales are modeled.")
        if any(not d.get("path",{}).get("supported") for d in trades):
            issues.append("Unsupported or inconsistent 1099-B. Aggregate held for review.")
        else:
            for code in "AD":
                group = [d for d in trades if d["path"]["code"]==code]
                if not group or (len(group)>1 and any(d.get("decision")!="include" for d in group)):
                    issues.append(f"Confirm category {code} sales. Missing or multiple unconfirmed sources.")
                    continue
                for key, field, sign in [(code+" proceeds","proceeds",1),(code+" negative basis","basis",-1)]:
                    vals = [d["path"].get(field) for d in group]
                    if all(v is not None and v>=0 for v in vals):
                        put(key,sign*sum(vals),group)
                    else:
                        issues.append(f"Missing or invalid {code} {field}.")
                rows = [d for d in refs if code in d.get("path",{}).get("dates",{})]
                if len(group)!=1 or len(rows)!=1:
                    issues.append(f"Review 8949 {code} dates manually. One row per category is supported.")
                    continue
                src = group[0]["path"]
                row = rows[0]["path"]["dates"][code]
                if row[2:] != [src["proceeds"],src["basis"]]:
                    issues.append(f"8949 {code} proceeds or basis differ. Check lot identity.")
                    continue
                for key, value in zip(("acquired","sold"),row[:2]):
                    comparisons.append(dict(category=code,field=key,source=src[key],reference=value,
                                            input_id=group[0]["revision"],reference_id=rows[0]["revision"]))
                    if src[key] != value:
                        issues.append(f"8949 {code} {key} date differs. Confirm against the broker record.")
        divs = [d for d in sources if d["form"]=="1099-DIV"]
        amounts = [d.get("path",{}).get("DIV 2a") for d in divs]
        if amounts and None not in amounts and (len(divs)==1 or all(d.get("decision") in ("include", "distinct") for d in divs)):
            put("DIV 2a",sum(amounts),divs)
        else:
            issues.append("Verify 1099-DIV box 2a. Do not assume zero.")
    if k1s:
        issues.append("Verify each partner, participation, basis, at-risk limits, prior losses and all other Schedule E and Schedule 1 items.")
        rows = [d.get("path",{}) for d in k1s]
        if len(k1s)>1 and any(d.get("decision")!="include" for d in k1s):
            issues.append("Confirm each K-1 before combining partnerships.")
        elif not all(all(r.get(k) is not None for k in ("1","2","3","4a","4b","4c"))
                     and r["1"]>=0 and r["3"]==0 and r["4a"]+r["4b"]==r["4c"] for r in rows):
            issues.append("K-1 incomplete, guaranteed payments inconsistent or activity outside scope.")
        else:
            for box in ("1","4c","2"):
                put("K1 "+box,sum(r[box] for r in rows),k1s)
            if any(r["2"] for r in rows):
                issues.append("K-1 box 2 requires separate activity review. Form 8582 is comparison evidence only. No allowed loss inferred.")
            else:
                put("Allowed rental",0,k1s)

    def trace(target, scenario=False):
        ordered = {}
        def visit(k):
            if k in ordered:
                return ordered[k]["value"]
            if k not in RULES:
                value = 0 if scenario and k=="Allowed rental" else inputs.get(k)
                ordered[k] = dict(key=k,value=value,sources=origins.get(k,[]))
                return value
            deps, form, page = RULES[k]
            args = [visit(dep) for dep in deps]
            value = sum(args) if None not in args else None
            if k=="1040 7a" and value is not None and value<0:
                value=None
                issues.append("Net loss requires a separate loss-limitation calculation.")
            ordered[k] = dict(key=k,value=value,dependencies=deps,
                              authority=f"https://www.irs.gov/pub/irs-prior/{form}--2025.pdf#page={page}")
            return value
        visit(target)
        for k,row in ordered.items():
            row["reference_id"],row["expected"] = expected(k)
        return list(ordered.values())
    paths = {}
    if trades:
        paths["Capital gains"] = trace("1040 7a")
    if k1s:
        paths["Partnership income"] = trace("1040 8")
        if inputs.get("K1 2",0)<0 and all(d["path"]["2"]<=0 for d in k1s if d.get("path")):
            paths["Scenario only · no rental loss allowed"] = trace("1040 8",True)
    return dict(paths=paths, dates=comparisons, issues=list(dict.fromkeys(issues)),
                rental=inputs.get("K1 2"), rental_reference=expected("8582 1b")[1],
                magi_reference=expected("8582 6")[1],year=2025,review_required=True)
