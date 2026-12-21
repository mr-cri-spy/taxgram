"""2025 intake signals. Identifier pairs are used only within one review request."""
import re

SLOTS = {
    "W-2": ("f2_02", "f2_01"),
    "1099-INT": ("f2_2", "f2_3"),
    "1099-DIV": ("f2_3", "f2_4"),
}
LINES = {"W-2": ("1a","25a"), "1099-INT": ("2b",), "1099-DIV": ("3a","3b")}


def identity(kind, fields):
    if kind not in SLOTS:
        return None
    pair = tuple(str(fields.get(k+"[0]","")).strip().replace("-","") for k in SLOTS[kind])
    if all(re.fullmatch("[0-9]{9}",v) and len(set(v))>1 for v in pair):
        return (kind,*pair)
    return None


def signals(kind, text, fields, widgets):
    if re.search(r"(?im)^\s*(?:Form\s+)?W[- ]?2C\b",text) or "Corrected Wage and Tax Statement" in text:
        return "W-2c", "Corrected wage form · manual reconciliation"
    if kind in ("1099-INT","1099-DIV","FORM 1099-B") and "CORRECTED" in text.upper():
        if any(v not in ("", "None", "/Off") for v in widgets):
            return kind, "Correction box marked"
    if kind in SLOTS and re.search(r"(?im)^\s*(?:CORRECTED|REVISED)\s+(?:FORM\s+)?"+re.escape(kind)+r"\b",text):
        return kind, "Correction heading"
    return kind, None


def intake_findings(items):
    findings=[]
    for d in items:
        if d["decision"]=="exclude" or d["role"]!="input":
            continue
        kind=d["form"]
        prior=[other for other in items if other["decision"]!="exclude" and
               other["revision"] in d.get("related",[]) and other["role"]=="input"
               and other["form"]==kind]
        if not prior and not d.get("correction"):
            continue
        changed=[]
        for old in prior:
            for line in LINES.get(kind,()):
                a=old["facts"].get(line,{}).get("cents")
                b=d["facts"].get(line,{}).get("cents")
                if a!=b:
                    changed.append(dict(document=old["revision"],line=line,before=a,after=b))
        manual=kind in ("W-2c","FORM 1099-B") or not d["facts"]
        related=prior+[d]
        findings.append(dict(document=d["revision"],form=kind,
            related=[o["revision"] for o in prior],changes=changed,
            signal=d.get("correction") or ("Same payer and recipient · changed boxes" if changed
                                          else "Same payer and recipient · matching boxes"),
            manual=manual,held=manual or any(o["decision"]=="pending" for o in related)))
    return findings
