"""Offline 2025 case importer. Use a trusted local ZIP and restricted storage only."""
import argparse
import hashlib
import io
import json
import os
import re
import sqlite3
import zipfile
from decimal import Decimal
from pathlib import Path
from .return_paths import analyze, parse_path
from .intake import identity, signals, intake_findings, LINES, source_comparisons, reconciliation_groups



# Reviewed template slots only. Unrecognized layouts remain in the review queue.
SLOTS = {
    "W-2": {"1a": ("1", "f1_09"), "25a": ("2", "f1_10")},
    "1099-INT": {"2b": ("1", "f2_9")},
    "1099-DIV": {"3a": ("1b", "f2_10"), "3b": ("1a", "f2_9")},
}
REFERENCE = {"1a": "f1_47", "2b": "f1_59", "3a": "f1_60", "3b": "f1_61", "25a": "f2_17"}


def cents(value):
    raw = str(value).strip()
    if not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]{1,2})?", raw):
        return None
    return int(Decimal(raw.replace(",", "")) * 100)


# Scope: selected 2025 templates. Supplemental observations never populate 1040 facts.
EXTRA = {
    "SCHEDULE A": ("Itemized Deductions", {"A 1":"f1_3", "A 5b":"f1_8", "A 8a":"f1_15",
                                          "A 11":"f1_23", "A 17":"f1_30"}),
    "SCHEDULE B": ("Interest and Ordinary Dividends", {"B 4":"f1_33", "B 6":"f1_64"}),
    "SCHEDULE SE": ("Self-Employment Tax", {"SE 12":"f1_21", "SE 13":"f1_22"}),
    "SCHEDULE 2": ("Additional Taxes", {"Schedule 2 line 21":"f2_24"}),
    "SCHEDULE 8812": ("Credits for Qualifying Children", {"8812 line 14":"f1_19"}),
    "FORM 2441": ("Child and Dependent Care Expenses", {"2441 line 7":"f1_31"}),
    "FORM 8889": ("Health Savings Accounts", {"8889 line 13":"f1_14"}),
    "FORM 8959": ("Additional Medicare Tax", {"8959 line 18":"f1_20"}),
    "FORM 8960": ("Net Investment Income Tax", {"8960 line 17":"f1_27"}),
    "FORM 8995": ("Qualified Business Income Deduction", {"8995 line 15":"f1_31"}),
}
RECEIPTS = [
    ("PATIENT VISIT RECEIPT", "Date of Service:", "Amount Paid:", "Clinic payment"),
    ("PRESCRIPTION RECEIPT", "Date Filled:", "YOU PAY:", "Prescription charge"),
    ("OPTICAL PURCHASE RECEIPT", "Date:", "TOTAL CHARGED:", "Optical charge"),
]
CURRENCY = r"\$([0-9,]+\.\d{2})(?=\s|$)"


def supplement(kind, role, fields, pages):
    from .return_paths import parse_date
    def slot(key):
        return fields.get(key+"[0]")

    text = " ".join(pages[0].split())
    if role == "reference":
        if kind not in EXTRA or "2025" not in text:
            return []
        title, mapping = EXTRA[kind]
        if title.lower() not in text.lower():
            return []
        return [dict(label=k, cents=cents(slot(v)), page=int(v[1]), locator=v)
                for k,v in mapping.items() if cents(slot(v)) is not None]
    if role != "input":
        return []
    if kind == "FORM 1098" and "Mortgage Interest Statement" in text and str(slot("f2_1"))=="2025":
        value = cents(slot("f2_11"))
        return [] if value is None else [dict(label="Mortgage interest", cents=value, page=1,
                                                locator="1098 box 1 · f2_11")]
    if kind == "FORM 5498-SA" and str(slot("CopyHeader"))=="2025" and "Total contributions" in text:
        value = cents(slot("f1_21"))
        return [] if value is None else [dict(label="Calendar year contributions", cents=value,
                    page=1, locator="5498-SA box 2 · f1_21 · verify revision and account type")]
    result = []
    for title,date,anchor,label in RECEIPTS:
        if title not in text:
            continue
        for page, raw in enumerate(pages,1):
            blocks = raw.split(title)[1:]
            if not blocks or raw.count(anchor)!=len(blocks):
                return []
            for i, block in enumerate(blocks,1):
                dates = re.findall(re.escape(date)+r"\s*(\d{2}/\d{2}/\d{4})\b",block)
                values = re.findall(re.escape(anchor)+r"\s*"+CURRENCY,block)
                if len(dates)!=1 or not (parse_date(dates[0]) or "").startswith("2025-"):
                    return []
                if len(values)!=1 or cents(values[0]) is None:
                    return []
                result.append(dict(label=label, cents=cents(values[0]), page=page,
                                   locator=f"{anchor} entry {i} · {dates[0]}"))
        return result
    for title, year, anchor, label in [
        ("OFFICIAL DONATION RECEIPT",r"Donation Date: [A-Za-z]+ \d{1,2}, 2025\b","Donation Amount","Gift"),
        ("ANNUAL CONTRIBUTION STATEMENT",r"Tax Year January 1 [–-] December 31, 2025\b","TOTAL CONTRIBUTIONS","Gift"),
        ("EXPLANATION OF BENEFITS",r"\b2025\b","YOUR TOTAL RESPONSIBILITY:","EOB responsibility only"),
        ("PROPERTY TAX STATEMENT",r"Tax Year: 2025\b","Amount Paid","Property payment"),
    ]:
        if title not in text or not re.search(year,text):
            continue
        if sum(p.count(anchor) for p in pages)!=1:
            return []
        if label=="Property payment":
            match = re.search(r"Amount Paid Method Confirmation \d{2}/\d{2}/\d{4} ✓ PAID (\d{2}/\d{2}/2025) ",text)
            if not match or not parse_date(match[1]):
                return []
            anchor = match[0].strip()
        values = re.findall(re.escape(anchor)+r"\s*"+CURRENCY,text)
        if len(values)==1 and cents(values[0]) is not None:
            return [dict(label=label, cents=cents(values[0]), page=1,
                         locator=anchor if label!="Property payment" else "Amount paid · "+match[1])]
    return []


def support_review(docs):
    rows = []
    for label, target in [("Gift","A 11"),("Property payment","A 5b"),("Mortgage interest","A 8a")]:
        def entries(key,role):
            return [(d,field["cents"]) for d in docs if d["role"]==role and d["decision"]!="exclude"
                    for field in d.get("observations",[]) if field["label"]==key]
        sources,refs = entries(label,"input"),entries(target,"reference")
        if not (sources or refs):
            continue
        confirmed = sources and (len(sources)==1 or all(d["decision"]=="include" for d,_ in sources))
        candidate = sum(v for _,v in sources) if confirmed else None
        expected = refs[0][1] if len(refs)==1 else None
        rows.append(dict(label=label, target=target, sources=[d["revision"] for d,_ in sources],
                         references=[d["revision"] for d,_ in refs], candidate=candidate, expected=expected,
                         difference=None if None in (candidate,expected) else candidate-expected))
    return rows


def voucher_amount(page, text):
    """One supported printed layout. Reject ambiguous values and other years."""
    compact = " ".join(text.split())
    if not (re.search(r"Form 1040-\s*V\b", compact) and "Payment Voucher 2025" in compact
            and "Dollars" in compact and "check or money order" in compact
            and not page.rotation and abs(float(page.mediabox.width)-612)<1
            and abs(float(page.mediabox.height)-792)<1):
        return None
    labels, values = [], []

    def locate(raw, cm, tm, *_):
        x = tm[4]*cm[0] + tm[5]*cm[2] + cm[4]
        y = tm[4]*cm[1] + tm[5]*cm[3] + cm[5]
        token = raw.strip()
        if 470 <= x <= 555 and 174 <= y <= 181 and token=="Dollars":
            labels.append(token)
        if 440 <= x <= 574 and 161 <= y <= 169 and token:
            values.append(token)

    page.extract_text(visitor_text=locate)
    if len(labels)==len(values)==1 and re.fullmatch(r"\d{1,3}(?:,\d{3}){0,2}",values[0]):
        return cents(values[0])
    return None


def checklist(pdf, pages):
    """Read selected fields only. Missing year never inherits the case year."""
    if len(pages)!=2 or "Rev. November 2024" not in pages[0] or "Due Diligence Checklist" not in pages[0]:
        return None
    if "Do you certify" not in pages[1] or "CTC/ACTC/ODC" not in pages[0]:
        return None
    boxes = {}
    year = []
    for n,page in enumerate(pdf.pages,1):
        for ref in page.get("/Annots",[]):
            obj=ref.get_object()
            key=str(obj.get("/T",""))
            if key=="f1_1[0]" and n==1:
                year.append(str(obj.get("/V","")).strip())
            if key not in ("c1_1[0]","c1_2[0]","c1_3[0]","c1_4[0]","c2_9[0]","c2_9[1]"):
                continue
            value=str(obj.get("/V"))
            if (key in boxes or not key.startswith("c"+str(n)) or obj.get("/FT")!="/Btn"
                    or value not in ("/1","/Off") or str(obj.get("/AS"))!=value):
                return None
            boxes[key]=value=="/1"
    if len(boxes)!=6:
        return None
    claims=[name for i,name in enumerate(["EIC","CTC/ACTC/ODC","AOTC","HOH"],1)
            if boxes[f"c1_{i}[0]"]]
    yes,no=boxes["c2_9[0]"],boxes["c2_9[1]"]
    return dict(claims=claims,year_verified=year in (["25"],["2025"]),
                certification="Conflicting" if yes and no else "Yes" if yes else "No" if no else "Blank")


def closing_review(items):
    docs=[d for d in items if d["role"]=="reference" and d["decision"]!="exclude"]
    vouchers=[d for d in docs if d["form"]=="1040-V"]
    returns=[d for d in docs if d["form"]=="1040"]
    def single(group,label):
        if len(group)==1:
            return next((o["cents"] for o in group[0].get("observations",[]) if o["label"]==label),None)
    rows=[]
    if vouchers:
        amount=single(vouchers,"Voucher amount")
        balance=single(returns,"1040 line 37")
        rows.append(dict(kind="voucher",amount=amount,balance=balance,
                         difference=None if None in (amount,balance) else amount-balance,
                         documents=[d["revision"] for d in vouchers+returns]))
    for d in docs:
        if d.get("checklist"):
            rows.append(dict(kind="checklist",documents=[d["revision"]],**d["checklist"]))
    return rows


def extract(blob, role, *, group=None):
    from pypdf import PdfReader
    pdf = PdfReader(io.BytesIO(blob))
    if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 100:
        raise ValueError("Unsupported PDF")
    pages = [p.extract_text() for p in pdf.pages]
    text = pages[0]
    fields = dict(pdf.get_form_text_fields() or {})
    widgets=[]
    for page in pdf.pages:
        for ref in page["/Annots"] if "/Annots" in page else []:
            obj = ref.get_object()
            if str(obj.get("/T"))=="c2_1[0]":
                widgets.extend([str(obj.get("/V")),str(obj.get("/AS"))])
            if "/T" in obj and "/V" in obj:
                key = str(obj["/T"])
                if key in fields and fields[key] != obj["/V"]:
                    fields[key] = None
                else:
                    fields[key] = obj["/V"]
    kind = "Review"
    slots = {}
    if role == "reference" and "Individual Income Tax Return" in text and "1040" in text and "2025" in text and "1a" in text and "1z" in text:
        kind = "1040"
        slots = {k: (k, v) for k, v in REFERENCE.items()}
    if role == "input":
        for tag, year_key in (("1099-INT", "CalendarYear2_1[0]"), ("1099-DIV", "f2_1[0]"),
                              ("W-2", None)):
            if tag in text and (str(fields.get(year_key)) == "2025" if year_key else
                                "2025" in text and "Wages, tips" in text and "1040" not in text):
                kind, slots = tag, SLOTS[tag]
                break
    if kind == "Review":
        title = re.match(r"(?:Form\s*(?:1098|1099-B|5498-SA|[0-9]{4})|Schedule\s+(?:K-1|8812|SE|[12ABDE]))\b",
                         text.strip(), re.I)
        if title:
            kind = " ".join(title[0].upper().split())
        elif "1040-V" in text:
            kind = "1040-V"
        elif role == "input":
            for pattern, category in [(r"donat|contribution|charitable", "Contribution"),
                                      (r"property tax|tax office", "Property tax"),
                                      (r"clinic|pharmacy|dental|eye center|medical", "Medical")]:
                if re.search(pattern, text, re.I):
                    kind = category
                    break
    if role=="reference" and kind=="1040":
        for label,num in [("7a","f1_70"),("8","f1_72"),("9", "f1_73"),("10","f1_74"),("11a","f1_75"),("12e","f2_02"),("13a","f2_03"),("14","f2_05"),("15","f2_06"),("16","f2_08"),("18","f2_10"),("19","f2_11"),("21","f2_13"),("22","f2_14"),("23","f2_15"),("24","f2_16"),("33","f2_29"),("37","f2_35")]:
            slots[label]=(label,num)
    pair = None
    correction = None
    related = []
    if role=="input":
        kind,correction=signals(kind,text,fields,widgets)
        if kind=="W-2c":
            slots={}
        if kind=="SCHEDULE K-1" and fields.get("c1_2[0]") not in ("/Off",None):
            correction="Check amended K-1"
        pair=identity(kind,fields)
        if group and pair:
            related=group(pair)
    facts = {}
    for line, (box, slot) in slots.items():
        value = cents(fields.get(slot + "[0]"))
        if value is not None:
            facts[line] = dict(box=box, slot=slot, cents=value)
    observations=supplement(kind,role,fields,pages)
    marks=None
    if role=="reference":
        if kind=="1040-V" and len(pages)==1:
            value=voucher_amount(pdf.pages[0],text)
            if value is not None:
                observations.append(dict(label="Voucher amount",cents=value,page=1,locator="1040-V · Dollars"))
        elif kind=="1040" and len(pages)>=2 and "amount you owe" in pages[1].lower():
            value=cents(fields.get("f2_35[0]"))
            if value is not None:
                observations.append(dict(label="1040 line 37",cents=value,page=2,locator="f2_35"))
        elif kind=="FORM 8867":
            marks=checklist(pdf,pages)
    payroll = {}
    if role=="input" and kind in ("W-2","SCHEDULE K-1"):
        owner = fields.get(("f1_01" if kind=="W-2" else "f1_9")+"[0]")
        if group and pair and owner:
            payroll["prior_owner"]=group(("owner",re.sub(r"[^0-9]","",str(owner))))
        if kind=="W-2":
            payroll.update(ss=cents(fields.get("f1_11[0]")),med=cents(fields.get("f1_13[0]")))
        elif str(fields.get("Line14[0]","")).strip()=="A":
            payroll["se"]=cents(fields.get("f1_60[0]"))
    return dict(payroll=payroll,form=kind, correction=correction, identity_known=bool(pair), related=related, checklist=marks, observations=observations, pages=len(pages), text_pages=sum(bool(t.strip()) for t in pages),
                facts=facts, role=role, review=True, path=parse_path(kind, role, fields, text))


def ingest(db, archive):
    with zipfile.ZipFile(archive) as z:
        entries = [i for i in z.infolist() if not i.is_dir()]
        if len(entries) > 100 or sum(i.file_size for i in entries) > 100_000_000:
            raise ValueError("Archive too large")
        for entry in entries:
            groups = set(entry.filename.split("/")[:-1]) & {"2025-FromAccount", "2025-ToAccount"}
            if len(groups) != 1 or not entry.filename.lower().endswith(".pdf") or entry.file_size > 20_000_000:
                raise ValueError("Expected 2025-FromAccount or 2025-ToAccount PDF")
            role = "input" if "2025-FromAccount" in groups else "reference"
            blob = z.read(entry)
            digest = hashlib.sha256(blob).hexdigest()
            previous = db.execute("SELECT role FROM docs WHERE digest=?", (digest,)).fetchone()
            if previous:
                if previous[0] != role:
                    raise ValueError("Same document on both sides")
                continue
            record = extract(blob, role)
            db.execute("INSERT INTO docs(digest,role,record) VALUES(?,?,?)",
                       (digest, role, json.dumps(record)))


def report(db, case, cutoff):
    docs = [dict(json.loads(raw), revision=n, digest=digest, recorded_at=stamp)
            for n, digest, raw, stamp in db.execute(
                "SELECT id,digest,record,stamp FROM docs WHERE id<=? ORDER BY id", (cutoff,))]
    return reconcile(case, docs)


def reconcile(case, docs):
    checks = []
    for line in REFERENCE:
        inputs = [d for d in docs if d["role"] == "input" and line in d["facts"]]
        refs = [d for d in docs if d["role"] == "reference" and line in d["facts"]]
        amount = sum(d["facts"][line]["cents"] for d in inputs) if inputs else None
        expected = refs[0]["facts"][line]["cents"] if len(refs) == 1 else None
        checks.append(dict(line=line,
                           authority="https://www.irs.gov/pub/irs-prior/f1040--2025.pdf#page=" + ("2" if line == "25a" else "1"),
                           edges=[dict(source=d["digest"], box=d["facts"][line]["box"],
                                       target="1040/" + line, valid_from="2025-01-01",
                                       valid_until="2026-01-01", recorded_revision=d["revision"])
                                  for d in inputs], inputs=[d["revision"] for d in inputs],
                           references=[d["revision"] for d in refs], candidate_cents=amount,
                           expected_cents=expected, status="blocked" if None in (amount, expected)
                           else "match" if amount == expected else "difference"))
    return dict(case=case, year=2025, documents=docs, checks=checks, analysis=analyze(docs),
                scope="Partial input sums only. Review all documents and possible duplicate or corrected forms before use. No filing.")



def review_actions(report):
    """Scope requests to this case. Only allow fixed client-facing text."""
    docs = [d for d in report["documents"] if d["decision"] != "exclude"]
    if not docs:
        return []
    actions = []

    def add(key, title, lines, sources, message=None):
        actions.append(dict(key=key, title=title, lines=lines,
                            documents=sorted(set(sources)), request=message))

    analysis = report.get("analysis", {})
    dates = [v for v in analysis.get("dates", [])
             if not v["source"] or v["source"] != v["reference"]]
    if dates:
        add("trades", f"Check {len(dates)} trade date discrepancies" if len(dates)>1
            else "Check one trade date discrepancy", ["7a", "9"],
            [v[k] for v in dates for k in ("input_id", "reference_id")],
            "Please provide the broker confirmations showing both purchase and sale dates "
            "for your 2025 sales reported on Form 1099-B. Include any corrected statements.")
    k1s = [d for d in docs if d["role"]=="input" and d["form"]=="SCHEDULE K-1"]
    if any(d.get("path", {}).get("2") for d in k1s):
        add("rental", "Review rental activity and prior losses", ["8","9"],
            [d["revision"] for d in k1s if d.get("path", {}).get("2")],
            "For each rental partnership, please share any prior-year suspended loss worksheets "
            "and basis records you have. Tell us how you participated in each activity in 2025.")
    if k1s and analysis.get("rental") is None:
        add("partners", "Check K-1 selections, amounts and activity types", ["8","9"],
            [d["revision"] for d in k1s])
    groups = [
        ("wages", ["1a","25a"], "W-2", "Please confirm which 2025 wage statements are current "
         "and which were replaced. Include any corrected W-2s."),
        ("interest", ["2b"], "1099-INT", "Please confirm the current 2025 interest statements "
         "for each payer and include any corrections."),
        ("dividends", ["3a","3b"], "1099-DIV", "Please confirm the current 2025 dividend statements "
         "for each payer and include any corrections."),
    ]
    for key, lines, form, question in groups:
        checks = [c for c in report["checks"] if c["line"] in lines]
        ids = [i for c in checks for i in c["inputs"]]
        if any(c["status"]=="review" and c["inputs"] and c["candidate_cents"] is None for c in checks):
            add(key, "Confirm current "+form+" statements", lines, ids, question)
        elif any(c["status"]=="difference" or len(c["references"])>1 for c in checks):
            add(key, "Reconcile "+form+" with the preparer copy", lines,
                ids+[i for c in checks for i in c["references"]])
    if analysis.get("paths"):
        add("coverage", "Confirm remaining income sources", ["1z","9"], [],
            "Please confirm whether you had any additional wages, IRA or pension distributions, "
            "Social Security benefits or other income in 2025. If so, share the related statements.")
    for row in report.get("support", []):
        if row["difference"] != 0:
            add("support-"+row["target"], "Check Schedule "+row["target"]+" evidence", [],
                row["sources"]+row["references"])
    for row in report.get("closing",[]):
        if row["kind"]=="voucher":
            add("voucher","Reconcile voucher with return and payment records",["37"],row["documents"])
        else:
            add("checklist-"+str(row["documents"][0]),"Verify Form 8867 year and certification",[],row["documents"])
    manual = [d["revision"] for d in docs if not d["facts"] and not d.get("path") and not d.get("observations") and not d.get("checklist")]
    if manual:
        add("manual", "Inspect documents without mapped fields", [], manual)
    return actions


def preview(client, records, decisions):
    if decisions.keys() - records.keys():
        raise ValueError("Document selection is stale")
    items = list(records.values())
    for item in items:
        item["decision"] = decisions.get(item["digest"], "pending")
    comparisons = source_comparisons(items)
    findings=intake_findings(items)
    held={f["document"] for f in findings if f["held"]}
    blocked={line for f in findings if f["held"]
             for line in LINES.get("W-2" if f["form"]=="W-2c" else f["form"],())}
    groups = reconciliation_groups(items)
    conflicts = {line for group in groups for line in group["blocked"]}
    active=[d for d in items if d["decision"]!="exclude"]
    copies = [d for d in items if d["role"] == "reference" and d["form"] == "1040"]
    ambiguous = len(copies) > 1 and (any(d["decision"] == "pending" for d in copies)
                                     or sum(d["decision"] != "exclude" for d in copies) > 1)
    # Do not splice disjoint boxes from different versions of the preparer copy.
    if ambiguous:
        active = [dict(d, path={}, observations=[]) if d in copies else d for d in active]
    if conflicts.intersection(LINES["1099-DIV"]):
        active = [dict(d, path={**d.get("path", {}), "DIV 2a": None})
                  if d["form"] == "1099-DIV" and d["role"] == "input" else d for d in active]
    # Preserve document lineage but withhold affected totals in the review graph.
    if any(f["held"] and f["form"]=="1099-DIV" for f in findings):
        active=[dict(d,path={**d.get("path",{}),"DIV 2a":None})
                if d["revision"] in held and d["form"]=="1099-DIV" else d for d in active]
    if any(f["held"] and f["form"]=="FORM 1099-B" for f in findings):
        active=[dict(d,path={**d.get("path",{}),"supported":False})
                if d["revision"] in held and d["form"]=="FORM 1099-B" else d for d in active]
    result = reconcile(client, active)
    result["reconciliation"] = groups
    result["copy_hold"] = ambiguous
    result["intake"]=findings
    result["comparisons"] = comparisons
    result["documents"] = items
    result["tasks"] = []
    if ambiguous:
        result["tasks"].append("Select a single preparer copy and exclude superseded returns.")
    for group in groups:
        if any(p["held"] for p in group["pairs"]):
            result["tasks"].append(f"Check overlapping {group['form']} statements. "
                                   "Exclude replaced copies or verify separate sources.")
        if group["blocked"] and not group["pending"] and not any(p["held"] for p in group["pairs"]):
            result["tasks"].append("Inspect missing boxes on selected statements for lines "
                                   + ", ".join(group["blocked"]) + ".")
    for d in items:
        if not d["facts"] and not d.get("path") and not d.get("observations") and not d.get("checklist") and d["decision"] != "exclude":
            result["tasks"].append(f"Review document #{d['revision']} manually. No mapped fields.")
    # A partial replacement must not turn a different payer's subtotal into a match.
    retained = {d["revision"] for d in active}
    for group in comparisons:
        for field in group["fields"]:
            if all(value is None for value in field["amounts"]):
                continue
            for number, value in zip(group["documents"], field["amounts"]):
                if number in retained and value is None:
                    blocked.add(field["line"])
                    result["tasks"].append(
                        f"Check document #{number} for line {field['line']}. "
                        "A related statement has a value but this box could not be read."
                    )
    for check in result["checks"]:
        line = check["line"]
        for role, key in (("input", "candidate_cents"), ("reference", "expected_cents")):
            group = [d for d in items if d["role"] == role and line in d["facts"]]
            if len(group) > 1 and any(d["decision"] == "pending" for d in group):
                check[key] = None
                check["status"] = "review"
                result["tasks"].append(f"Line {line} has multiple {role} documents. Include or exclude each.")
        if ambiguous:
            check["expected_cents"] = None
            check["status"] = "review"
        if line in conflicts:
            check["candidate_cents"] = None
            check["status"] = "review"
        if line in blocked:
            check["candidate_cents"]=None
            check["status"]="review"
            result["tasks"].append(f"Line {line} needs correction review.")
        if not check["inputs"]:
            result["tasks"].append(f"Line {line} needs evidence or confirmation it does not apply.")
        if len(check["references"]) > 1:
            result["tasks"].append(f"Line {line} needs one reference return.")
        if check["status"] == "difference":
            result["tasks"].append(f"Reconcile the difference on line {line} before proceeding.")
    result["closing"] = closing_review(active)
    result["support"] = support_review(items)
    result["actions"] = review_actions(result)
    for f in findings:
        if f["held"] and not any(f["document"] in a["documents"] and a["key"] in ("wages","interest","dividends") for a in result["actions"]):
            result["actions"].append(dict(key="intake-"+str(f["document"]),title="Verify possible correction · "+f["form"],
                                          documents=f["related"]+[f["document"]],lines=[],request=None))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("case")
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--as-of", type=int, default=2**63-1)
    args = parser.parse_args()
    if not re.fullmatch("[a-z0-9_-]{1,48}", args.case):
        parser.error("Use an opaque lowercase case key")
    os.umask(0o077)
    args.root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.root.stat().st_mode & 0o077:
        parser.error("Use a private directory with mode 0700")
    with sqlite3.connect(args.root / (args.case + ".sqlite")) as db:
        db.execute("CREATE TABLE IF NOT EXISTS docs(id INTEGER PRIMARY KEY, digest TEXT UNIQUE, role TEXT, record TEXT, stamp TEXT DEFAULT CURRENT_TIMESTAMP)")
        db.execute("BEGIN IMMEDIATE")
        if args.archive:
            ingest(db, args.archive)
        result = report(db, args.case, args.as_of)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
