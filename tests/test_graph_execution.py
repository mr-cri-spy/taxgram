from decimal import Decimal

from taxgram.execution import ExecutionPlanStatus, GraphExecutionPlanner
from taxgram.graph import TaxKnowledgeGraph
from taxgram.models import FactStatus, FactValue, TaxEdge, TaxNode, VerificationStatus


def _field(node_id: str, *, status: str = "reviewed") -> TaxNode:
    return TaxNode(node_id, "FormField", node_id, 2025, ("irs:form",), {"catalog_status": status})


def _edge(edge_id: str, source: str, target: str, status: VerificationStatus) -> TaxEdge:
    return TaxEdge(edge_id, source, target, "CALCULATED_FROM", 2025, ("irs:form",),
                   verification_status=status)


def test_plans_reviewed_dependencies_in_topological_order() -> None:
    graph = TaxKnowledgeGraph()
    graph.add_node(_field("input"))
    graph.add_node(_field("total"))
    graph.add_edge(_edge("input-to-total", "input", "total", VerificationStatus.REVIEWED))
    fact = FactValue("fact-1", "input", Decimal("125.50"), 2025, FactStatus.VERIFIED)

    plan = GraphExecutionPlanner().plan(graph, "total", 2025, {"input": fact})

    assert plan.status is ExecutionPlanStatus.READY
    assert plan.evaluation_order == ("input", "total")
    assert plan.required_fact_ids == ("fact-1",)
    assert plan.dependency_edges == ("input-to-total",)
    assert plan.blockers == ()


def test_candidate_edge_blocks_instead_of_being_ignored() -> None:
    graph = TaxKnowledgeGraph()
    graph.add_node(_field("input"))
    graph.add_node(_field("total"))
    graph.add_edge(_edge("candidate-edge", "input", "total", VerificationStatus.EXTRACTED))

    plan = GraphExecutionPlanner().plan(graph, "total", 2025, {})

    assert plan.status is ExecutionPlanStatus.BLOCKED
    assert any(item.code == "unreviewed_calculation_edge" for item in plan.blockers)


def test_unreviewed_field_catalog_blocks_verified_fact() -> None:
    graph = TaxKnowledgeGraph()
    graph.add_node(_field("input", status="extracted_not_reviewed"))
    fact = FactValue("fact-1", "input", Decimal("10"), 2025, FactStatus.VERIFIED)

    plan = GraphExecutionPlanner().plan(graph, "input", 2025, {"input": fact})

    assert plan.status is ExecutionPlanStatus.BLOCKED
    assert any(item.code == "unreviewed_field_catalog" for item in plan.blockers)


def test_unknown_and_conflicting_facts_block() -> None:
    for fact_status, expected in (
        (FactStatus.UNKNOWN, "unknown_input"),
        (FactStatus.CONFLICTING, "conflicting_input"),
    ):
        graph = TaxKnowledgeGraph()
        graph.add_node(_field("input"))
        fact = FactValue("fact-1", "input", None, 2025, fact_status)
        plan = GraphExecutionPlanner().plan(graph, "input", 2025, {"input": fact})
        assert plan.status is ExecutionPlanStatus.BLOCKED
        assert any(item.code == expected for item in plan.blockers)


def test_cycles_are_reported() -> None:
    graph = TaxKnowledgeGraph()
    graph.add_node(_field("a"))
    graph.add_node(_field("b"))
    graph.add_edge(_edge("a-to-b", "a", "b", VerificationStatus.REVIEWED))
    graph.add_edge(_edge("b-to-a", "b", "a", VerificationStatus.REVIEWED))

    plan = GraphExecutionPlanner().plan(graph, "a", 2025, {})

    assert plan.status is ExecutionPlanStatus.CYCLE
    assert any(item.code == "dependency_cycle" for item in plan.blockers)


def test_tax_year_mismatch_blocks() -> None:
    graph = TaxKnowledgeGraph()
    graph.add_node(TaxNode("input", "FormField", "input", 2024, ("irs:form",),
                           {"catalog_status": "reviewed"}))
    fact = FactValue("fact-1", "input", Decimal("10"), 2025, FactStatus.VERIFIED)

    plan = GraphExecutionPlanner().plan(graph, "input", 2025, {"input": fact})

    assert plan.status is ExecutionPlanStatus.BLOCKED
    assert any(item.code == "tax_year_mismatch" for item in plan.blockers)


def test_unreviewed_irs_source_catalog_blocks_execution() -> None:
    graph = TaxKnowledgeGraph()
    graph.add_node(TaxNode("irs:form", "IRS_Source", "IRS Form", 2025, ("irs:form",),
                           {"catalog_status": "extracted_not_reviewed"}))
    graph.add_node(_field("input"))
    graph.add_edge(TaxEdge("defines-input", "irs:form", "input", "DEFINES_FIELD", 2025,
                           ("irs:form",), verification_status=VerificationStatus.REVIEWED))
    fact = FactValue("fact-1", "input", Decimal("10"), 2025, FactStatus.VERIFIED)

    plan = GraphExecutionPlanner().plan(graph, "input", 2025, {"input": fact})

    assert plan.status is ExecutionPlanStatus.BLOCKED
    assert any(item.code == "unreviewed_source_catalog" for item in plan.blockers)
