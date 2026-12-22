"""Graph traversal and transparent checks for synthetic execution traces."""
from collections import deque
from urllib.parse import unquote
from engine import T, KG, RDF, Engine, node
from payroll_rules import operate


def traverse(projection, start, direction="backward", limit=2000):
    """Follow actual projected edges. Forward reverses dependency arrows."""
    if direction not in ("forward", "backward", "both"):
        raise ValueError("Invalid traversal direction")
    nodes = {n["id"]: n for n in projection["nodes"]}
    if start not in nodes:
        raise ValueError("Unknown graph node")
    adjacency = {key: [] for key in nodes}
    for edge in projection["links"]:
        a, b = edge["source"], edge["target"]
        if a not in nodes or b not in nodes:
            continue
        if direction in ("backward", "both"):
            adjacency[a].append((b, edge))
        if direction in ("forward", "both"):
            adjacency[b].append((a, edge))
    for neighbors in adjacency.values():
        neighbors.sort(key=lambda pair: (pair[0], pair[1]["kind"]))
    parents, queue, edges = {start: None}, deque([start]), {}
    truncated = False
    while queue:
        current = queue.popleft()
        for nxt, edge in adjacency[current]:
            if nxt not in parents:
                if len(parents) >= limit:
                    truncated = True
                    continue
                parents[nxt] = {"node": current, "kind": edge["kind"]}
                queue.append(nxt)
            edges[(edge["source"], edge["target"], edge["kind"])] = edge
    outputs = [{"id": key, "label": n["label"], "display": n.get("display", {})}
               for key, n in nodes.items() if key in parents and n["kind"] == "calculation"]
    outputs.sort(key=lambda n: (n["display"].get("name", n["label"]), n["id"]))
    return {"start": start, "direction": direction, "parents": parents,
            "links": list(edges.values()), "truncated": truncated,
            "outputs": outputs}


def independent_operation(op, values):
    """Independent arithmetic checks for simple operations only."""
    if op == "sum": return sum(values)
    if op == "difference" and len(values) == 2: return values[0] - values[1]
    if op == "subtract_floor" and len(values) == 2: return max(0, values[0] - values[1])
    if op == "minimum" and values: return min(values)
    if op == "maximum" and values: return max(values)
    if op == "positive" and len(values) == 1: return max(0, values[0])
    if op == "nonnegative_minimum" and values: return max(0, min(values))
    return None


def validate_execution(dataset, target, facts, result):
    """Check trace structure and arithmetic. Complex methods are replayed only.

    This is not independent tax-law validation or a comparison to a filed return.
    """
    g = dataset.graph(KG)
    available = {str(node(k)): v for k, v in facts.items()}
    outputs = {str(g.value(r, T.output)): r for r in g.subjects(RDF.type, T.TaxRule)}
    steps, errors, seen = [], [], set()
    required, pending = set(), [str(node(target))]
    while pending:
        field = pending.pop()
        if field in required or field not in outputs:
            continue
        required.add(field)
        pending.extend(str(x) for x in g.objects(outputs[field], T.requires))
    for step in result.get("trace", []):
        field = step.get("field")
        rule = outputs.get(field)
        issue = None
        operands_detail = []
        if field in seen or rule is None:
            issue = "Unknown or repeated output"
        elif str(rule) != step.get("rule") or str(g.value(rule, T.source)) != step.get("source"):
            issue = "Rule or source does not match the graph"
        else:
            operands = sorted(g.objects(rule, T.operand), key=lambda x: int(g.value(x, T.position)))
            inputs = [str(g.value(x, T.toNode)) for x in operands]
            if inputs != step.get("inputs") or any(x not in available for x in inputs):
                issue = "Operand order or input coverage does not match"
            else:
                op = str(g.value(rule, T.operation))
                values = [available[x] for x in inputs]
                operands_detail = [{"field": x, "cents": v} for x, v in zip(inputs, values)]
                checked = independent_operation(op, values)
                try:
                    expected = checked if checked is not None else operate(op, values)
                    if type(step.get("cents")) is not int or expected != step["cents"]:
                        issue = "Arithmetic mismatch"
                except (ValueError, TypeError, IndexError):
                    issue = "Operation could not be checked"
        state = "failed" if issue else ("arithmetic checked" if checked is not None else "replayed only")
        steps.append({"field": field, "rule": step.get("rule"), "source": step.get("source"),
                      "version": str(g.value(rule, T.version) or "") if rule else "",
                      "rule_status": str(g.value(rule, T.status) or "") if rule else "",
                      "valid_from": str(g.value(rule, T.validFrom) or "") if rule else "",
                      "valid_to": str(g.value(rule, T.validTo) or "") if rule else "",
                      "additional_sources": sorted(str(s) for s in g.objects(rule, T.supportedBy)) if rule else [],
                      "operands": operands_detail,
                      "inputs": step.get("inputs", []), "cents": step.get("cents"),
                      "state": state, "issue": issue})
        if issue:
            errors.append({"field": field, "issue": issue})
        else:
            available[field] = step["cents"]
        seen.add(field)
    root = str(node(target))
    if seen != required:
        errors.append({"field": root, "issue": "Trace does not match the target dependency closure"})
    if root not in seen or available.get(root) != result.get("cents"):
        errors.append({"field": root, "issue": "Missing or inconsistent target"})
    return {"target": root, "cents": result.get("cents"), "steps": steps,
            "errors": errors, "trace_consistent": not errors,
            "tax_correctness_verified": False,
            "note": "Simple arithmetic is checked separately. Other methods are replayed using the engine. "
                    "Candidate rules and synthetic values require independent tax review."}


def explain_field(dataset, identifier, facts):
    g = dataset.graph(KG)
    allowed = {str(g.value(r, T.output)): unquote(str(g.value(r, T.output)).split("/")[-1])
               for r in g.subjects(RDF.type, T.TaxRule)}
    if identifier not in allowed:
        raise ValueError("Select a calculated field in the graph")
    target = allowed[identifier]
    try:
        result = Engine(dataset).run(target, facts)
        return validate_execution(dataset, target, facts, result)
    except ValueError as exc:
        return {"target": identifier, "trace_consistent": False, "tax_correctness_verified": False,
                "blocked": str(exc), "steps": [], "errors": []}
