"""2025 intake signals. Identifier pairs are used only within one review request."""
import re

SLOTS = {
    "SCHEDULE K-1": ("f1_6","f1_9"),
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


def source_comparisons(items):
    """Retain related inputs across exclusions. Never infer which one is current."""
    sources = {d["revision"]: d for d in items
               if d["role"] == "input" and d["form"] in LINES}
    families = {}
    for revision, doc in sorted(sources.items()):
        # The extractor lists all earlier matches within this case. Group by the first.
        prior = [n for n in doc.get("related", ()) if n in sources and n < revision
                 and sources[n]["form"] == doc["form"]]
        first = min(prior, default=revision)
        families.setdefault(first, []).append(doc)

    groups = []
    for docs in families.values():
        if len(docs) < 2:
            continue
        kind = docs[0]["form"]
        fields = []
        for line in LINES[kind]:
            readings = [d["facts"].get(line, {}) for d in docs]
            amounts = [v.get("cents") for v in readings]
            box = next((v["box"] for v in readings if v.get("box")), None)
            delta = amounts[1] - amounts[0] if len(docs) == 2 and None not in amounts else None
            fields.append(dict(line=line, box=box, amounts=amounts, delta_cents=delta))
        # Selecting a whole dividend statement can also change Schedule D.
        reason = None
        if len(docs) != 2:
            reason = "Review each statement in the register. More than two records are related."
        elif any(None in f["amounts"] for f in fields):
            reason = "Review the missing boxes in the source documents before selecting statements."
        elif kind == "1099-DIV":
            distributions = [d.get("path", {}).get("DIV 2a") for d in docs]
            if None in distributions or len(set(distributions)) != 1:
                reason = "Check box 2a and Schedule D before selecting dividend statements in the register."
        group = dict(form=kind, documents=[d["revision"] for d in docs], fields=fields,
                     can_compare_pair=reason is None)
        if reason:
            group["manual_reason"] = reason
        groups.append(group)
    return groups


def reconciliation_groups(items):
    """Compare whole statements within one scoped case. Never choose a winner by order."""
    groups = []
    for form, lines in LINES.items():
        docs = sorted((d for d in items if d["role"] == "input" and d["form"] == form),
                      key=lambda d: d["revision"])
        if len(docs) < 2:
            continue

        def readings(d):
            return tuple(d["facts"].get(line, {}).get("cents") for line in lines)

        pairs = []
        for i, right in enumerate(docs):
            related = set(right.get("related", ()))
            values = readings(right)
            for left in docs[:i]:
                linked = left["revision"] in related
                # Different known identities are independent. A scan can lack both IDs.
                if not linked and left.get("identity_known") and right.get("identity_known"):
                    continue
                old = readings(left)
                equal = None not in values and old == values
                marked = bool(left.get("correction") or right.get("correction"))
                if not (linked or equal or marked):
                    continue
                risk = equal or marked or (linked and form == "W-2")
                status = "correction" if marked else "duplicate" if equal else "changed"
                involved = [left["decision"], right["decision"]]
                pairs.append(dict(documents=[left["revision"], right["revision"]],
                                  signal=status, linked=linked, requires_distinct=risk,
                                  held=risk and "exclude" not in involved and
                                  involved != ["distinct", "distinct"]))

        active = [d for d in docs if d["decision"] != "exclude"]
        pending = any(d["decision"] == "pending" for d in docs)
        blocked = list(lines) if pending or any(p["held"] for p in pairs) else []
        # Never match a subtotal when another retained statement lacks the same field.
        for line in lines:
            if line not in blocked and any(line not in d["facts"] for d in active):
                blocked.append(line)
        groups.append(dict(form=form, lines=list(lines), pairs=pairs,
                           documents=[d["revision"] for d in docs], blocked=blocked,
                           pending=pending))
    return groups
