"""Bounded explanations from one authorized review. No prompts or external calls."""

TITLES = {
    "1040 9": "Total income", "1040 7a": "Capital gain or loss",
    "1040 8": "Additional income", "1040 1z": "Total wages",
    "1040 1a": "Wages", "1040 2b": "Taxable interest",
    "1040 3a": "Qualified dividends", "1040 3b": "Ordinary dividends",
    "1040 25a": "W-2 withholding", "A 11": "Charitable gifts",
    "A 5b": "Real estate tax", "A 8a": "Mortgage interest",
}


def answer_book(report):
    graph = report["graph"]
    nodes = graph["nodes"]
    active = {f"doc-{d['revision']}": d["revision"] for d in report["documents"]
              if d["decision"] != "exclude"}
    if not active:
        return {}
    answers = {}
    for key, title in TITLES.items():
        if key not in nodes:
            continue
        node = nodes[key]
        # Only computational dependencies participate in this traversal.
        seen = set()
        pending = [key]
        while pending:
            current = pending.pop()
            if current not in seen:
                seen.add(current)
                pending.extend(nodes[current]["upstream"])
        inputs = sorted(active[k] for k in seen if k in active and nodes[k]["operation"]=="input")
        refs = sorted({active[e["from"]] for e in graph["edges"] if e["relation"]=="checks"
                       and e["to"] in seen and e["from"] in active})
        trace = [k for k in graph["order"] if k in seen and nodes[k]["kind"]!="Document"]
        reasons = []
        if "1040 7a" in seen:
            for item in graph["dates"]:
                if item["source"] != item["reference"]:
                    reasons.append(f"8949 {item['category']} · {item['field']} date differs. "
                                   f"Compare broker #{item['input_id']} with copy #{item['reference_id']}.")
            reasons.append("Confirm sale dates, basis, other trades, adjustments and loss carryovers.")
        if "Allowed rental" in seen and nodes["Allowed rental"]["value"] is None:
            reasons.append("Rental treatment is unresolved. Check participation, basis, at-risk limits and prior losses.")
        if node.get("note"):
            reasons.append(node["note"])
        for k in trace:
            n = nodes[k]
            if n["value"] is None and not n["upstream"] and n["kind"]!="Decision":
                reasons.append(f"Check evidence for {n['label']}.")
            elif n["state"]=="review":
                reasons.append(f"Resolve competing documents for {k} before using the result.")
            if n.get("expected") is not None and n["value"] not in (None,n["expected"]):
                reasons.append(f"{k} differs from the preparer copy. Verify selections and missing records.")
        if key.startswith("A ") and node["value"] is None:
            reasons.append("Verify the source amounts and select each distinct supporting record.")
        if key in ("1040 9","1040 3a","1040 3b"):
            qualified = nodes["1040 3a"]["value"]
            ordinary = nodes["1040 3b"]["value"]
            if None not in (qualified,ordinary) and qualified>ordinary:
                reasons.append("Qualified dividends exceed ordinary dividends. Check both boxes.")
        answers[key] = dict(title=title, inputs=inputs, references=refs, trace=trace,
                            reasons=list(dict.fromkeys(reasons)), affected=nodes[key]["impact"])
    return answers
