from copy import deepcopy

import pytest
from api import SYNTHETIC, explorer
from decisions import relevant_decisions
from engine import Engine, knowledge, node
from lineage import explain_field, traverse, validate_execution


def test_forward_and_backward_follow_real_edges():
    p = explorer.project("case")
    start = str(node("1040 1a"))
    target = str(node("1040 9"))
    forward = traverse(p, start, "forward")
    backward = traverse(p, target, "backward")
    assert target in forward["parents"]
    assert start in backward["parents"]
    assert any(x["id"] == target for x in forward["outputs"])
    assert not forward["truncated"]
    assert traverse(p, start, "both", limit=2)["truncated"]
    with pytest.raises(ValueError):
        traverse(p, "invented", "forward")


def test_trace_structure_arithmetic_and_tampering():
    d = knowledge()
    run = Engine(d).run("1040 9", SYNTHETIC)
    report = validate_execution(d, "1040 9", SYNTHETIC, run)
    assert report["trace_consistent"]
    assert not report["tax_correctness_verified"]
    assert all(s["state"] == "arithmetic checked" for s in report["steps"])
    changed = deepcopy(run)
    changed["trace"][-1]["cents"] += 100
    assert not validate_execution(d, "1040 9", SYNTHETIC, changed)["trace_consistent"]
    changed = deepcopy(run)
    changed["trace"][-1]["source"] = "https://example.invalid/"
    assert not validate_execution(d, "1040 9", SYNTHETIC, changed)["trace_consistent"]
    changed = deepcopy(run)
    changed["trace"] = changed["trace"][1:]
    assert not validate_execution(d, "1040 9", SYNTHETIC, changed)["trace_consistent"]


def test_missing_evidence_blocks_and_unknown_outputs_are_rejected():
    d = knowledge()
    assert "blocked" in explain_field(d, str(node("1040 9")), {})
    with pytest.raises(ValueError):
        explain_field(d, "unknown", SYNTHETIC)


def test_review_prompts_are_linked_to_graph_nodes():
    p = explorer.project("case")
    walk = traverse(p, str(node("1040 9")), "backward")
    assert "rental-basis" in {d["id"] for d in relevant_decisions(walk["parents"])}
    assert not relevant_decisions(["unrelated"])
