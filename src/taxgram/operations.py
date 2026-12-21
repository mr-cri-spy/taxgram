"""One authorized case at a time. Only summary fields leave the review service."""


def summarize(report):
    active = [d for d in report["documents"] if d["decision"] != "exclude"]
    checks = report["checks"]
    count = sum(c["status"] == "match" for c in checks)
    missing = [c["line"] for c in checks if not c["inputs"]]
    hold = [k for k,n in report["graph"]["nodes"].items()
            if n["kind"]=="Return" and n["value"] is None]
    questions = [a["title"] for a in report["actions"] if a["request"]]
    internal = [a["title"] for a in report["actions"] if not a["request"]]
    if missing and active:
        questions.append("Confirm applicability or supply records for lines "+", ".join(missing))
    differences = [k for k,n in report["graph"]["nodes"].items()
                   if n["state"].lower()=="difference"]
    if differences:
        internal.append("Reconcile differences on "+", ".join(differences))
    scans = sum(bool(d.get("scan")) and d["scan"]["decision"] != "verified" for d in active)
    if scans:
        internal.append(f"Inspect {scans} unverified image-only input(s)")
    gaps = [g for g in report.get("gaps", []) if g["status"] != "resolved"]
    internal.extend(f"{g['form']} evidence · {g['status']}" for g in gaps)
    if not active:
        title = "Intake"
        reason = "No active documents"
        questions = ["Collect source documents and confirm the tax year"]
        internal, hold = [], []
    elif differences or any(a["key"] in {"trades","partners"} for a in report["actions"]) or any(
        c["status"]=="review" for c in checks) or any(
        r.get("difference") not in (0,None) for r in report.get("closing",[])):
        title = "Priority"
        reason = "Conflicting records or amounts"
    elif questions or internal or hold or count<len(checks):
        title = "Review"
        reason = "Open checks or missing evidence"
    else:
        title = "Matched"
        reason = "Basic checks agree. Verify coverage separately."
    return dict(client=report["case"], open_gaps=len(gaps), pending_scans=scans,
                documents=len(active), matched=count, checks=len(checks),
                priority=title, reason=reason, questions=questions, internal=internal, holds=hold)


# The exercise server also imports this module. Keep it independent of private storage.
SOURCE_TOPICS = {
    "wages": ("Wage statements", "Include your current W-2s and any corrected statements."),
    "interest": ("Bank interest", "Include a 1099-INT for each bank that issued one."),
    "dividends": ("Dividends", "Upload your 1099-DIV statements and any corrections."),
}
SOURCE_LINES = {
    "wages": ("W-2", ("1a", "25a")),
    "interest": ("1099-INT", ("2b",)),
    "dividends": ("1099-DIV", ("3a", "3b")),
}


def evidence_gaps(report, requests):
    """Derive staff-only coverage from the current review and scoped portal events."""
    docs = report["documents"]
    checks = {c["line"]: c for c in report["checks"]}
    references = [d for d in docs if d["role"] == "reference" and d["form"] == "1040"
                  and d["decision"] != "exclude"]
    result = []
    for topic, (form, lines) in SOURCE_LINES.items():
        event = requests.get(topic, {})
        state = event.get("state")
        rows = [checks[n] for n in lines if n in checks]
        required = [c for c in rows if c["expected_cents"] and len(c["references"]) == 1]
        missing = [c for c in required if not c["inputs"]]
        # A blank, a zero or a missing preparer copy is not evidence that a form exists.
        if not required or len(references) != 1 or (not state and not missing):
            continue
        relevant = [c for c in rows if c["expected_cents"] is not None or c["inputs"]]
        contributors = {n for c in relevant for n in c["inputs"]}
        linked = set(event.get("documents", []))
        matches = all(c["status"] == "match" for c in relevant)
        # Existing or unidentified files may already contain the missing information.
        inspect_first = any(
            d["role"] == "input" and (
                d["form"] == form or (form == "W-2" and d["form"] == "W-2c")
                or d["form"] in {"Manual review", "Review", "OTHER"}
            ) for d in docs
        )
        status = "review"
        if state in {"Requested", "Correction"}:
            status = "waiting"
        elif state in {"Submitted", "Accepted"}:
            if matches and linked and linked == contributors and not event.get("unmapped"):
                status = "resolved" if state == "Accepted" else "submitted"
        elif missing and not inspect_first and not contributors and all(
                c["status"] != "review" for c in relevant):
            status = "missing"
        title, message = SOURCE_TOPICS[topic]
        result.append(dict(topic=topic, form=form, title=title, message=message,
                           lines=[c["line"] for c in relevant], state=state, status=status,
                           attached=sorted(linked)))
    return result
