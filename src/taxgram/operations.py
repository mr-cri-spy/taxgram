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
    return dict(client=report["case"], documents=len(active), matched=count, checks=len(checks),
                priority=title, reason=reason, questions=questions, internal=internal, holds=hold)
