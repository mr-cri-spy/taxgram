from decimal import Decimal

from taxgram.execution import ExecutionPlanStatus, GraphExecutionPlanner
from taxgram.graph import TaxKnowledgeGraph
from taxgram.models import FactStatus, FactValue, TaxEdge, TaxNode, VerificationStatus


def _add_approved_field(graph: TaxKnowledgeGraph, node_id: str, *, year: int = 2025) -> None:
    source_id = f"source:{node_id}"
    graph.add_node(TaxNode(source_id, "IRS_Source", source_id, year, ("irs:form",),
                           {"catalog_status": "reviewed"}))
    graph.add_node(TaxNode(node_id, "FormField", node_id, year, ("irs:form",),
                           {"catalog_status": "reviewed"}))
    graph.add_edge(TaxEdge(f"defines:{node_id}", source_id, node_id, "DEFINES_FIELD",
                           year, ("irs:form",), verification_status=VerificationStatus.REVIEWED))


def _edge(edge_id: str, source: str, target: str, status: VerificationStatus,
          *, year: int | None = 2025) -> TaxEdge:
    return TaxEdge(edge_id, source, target, "CALCULATED_FROM", year, ("irs:form",),
                   verification_status=status)


def test_plans_reviewed_dependencies_in_topological_order() -> None:
    graph = TaxKnowledgeGraph()
    _add_approved_field(graph, "input")
    _add_approved_field(graph, "total")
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
    _add_approved_field(graph, "input")
    _add_approved_field(graph, "total")
    graph.add_edge(_edge("candidate-edge", "input", "total", VerificationStatus.EXTRACTED))

    plan = GraphExecutionPlanner().plan(graph, "total", 2025, {})

    assert plan.status is ExecutionPlanStatus.BLOCKED
    assert any(item.code == "unreviewed_calculation_edge" for item in plan.blockers)


def test_unreviewed_field_catalog_blocks_verified_fact() -> None:
    graph = TaxKnowledgeGraph()
    graph.add_node(TaxNode("input", "FormField", "input", 2025, ("irs:form",),
                           {"catalog_status": "extracted_not_reviewed"}))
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
        _add_approved_field(graph, "input")
        fact = FactValue("fact-1", "input", None, 2025, fact_status)
        plan = GraphExecutionPlanner().plan(graph, "input", 2025, {"input": fact})
        assert plan.status is ExecutionPlanStatus.BLOCKED
        assert any(item.code == expected for item in plan.blockers)


def test_cycles_are_reported() -> None:
    graph = TaxKnowledgeGraph()
    _add_approved_field(graph, "a")
    _add_approved_field(graph, "b")
    graph.add_edge(_edge("a-to-b", "a", "b", VerificationStatus.REVIEWED))
    graph.add_edge(_edge("b-to-a", "b", "a", VerificationStatus.REVIEWED))

    plan = GraphExecutionPlanner().plan(graph, "a", 2025, {})

    assert plan.status is ExecutionPlanStatus.CYCLE
    assert any(item.code == "dependency_cycle" for item in plan.blockers)


def test_tax_year_mismatch_blocks() -> None:
    graph = TaxKnowledgeGraph()
    _add_approved_field(graph, "input", year=2024)
    fact = FactValue("fact-1", "input", Decimal("10"), 2025, FactStatus.VERIFIED)

    plan = GraphExecutionPlanner().plan(graph, "input", 2025, {"input": fact})

    assert plan.status is ExecutionPlanStatus.BLOCKED
    assert any(item.code in {"tax_year_mismatch", "source_tax_year_mismatch"}
               for item in plan.blockers)


def test_unreviewed_irs_source_catalog_blocks_execution() -> None:
    graph = TaxKnowledgeGraph()
    graph.add_node(TaxNode("irs:form", "IRS_Source", "IRS Form", 2025, ("irs:form",),
                           {"catalog_status": "extracted_not_reviewed"}))
    graph.add_node(TaxNode("input", "FormField", "input", 2025, ("irs:form",),
                           {"catalog_status": "reviewed"}))
    graph.add_edge(TaxEdge("defines-input", "irs:form", "input", "DEFINES_FIELD", 2025,
                           ("irs:form",), verification_status=VerificationStatus.REVIEWED))
    fact = FactValue("fact-1", "input", Decimal("10"), 2025, FactStatus.VERIFIED)

    plan = GraphExecutionPlanner().plan(graph, "input", 2025, {"input": fact})

    assert plan.status is ExecutionPlanStatus.BLOCKED
    assert any(item.code == "unreviewed_source_catalog" for item in plan.blockers)


def test_missing_source_definition_blocks_otherwise_approved_field() -> None:
    graph = TaxKnowledgeGraph()
    graph.add_node(TaxNode("input", "FormField", "input", 2025, ("irs:form",),
                           {"catalog_status": "reviewed"}))
    fact = FactValue("fact-1", "input", Decimal("10"), 2025, FactStatus.VERIFIED)

    plan = GraphExecutionPlanner().plan(graph, "input", 2025, {"input": fact})

    assert plan.status is ExecutionPlanStatus.BLOCKED
    assert any(item.code == "missing_source_definition" for item in plan.blockers)


def test_calculation_edge_tax_year_mismatch_blocks() -> None:
    graph = TaxKnowledgeGraph()
    _add_approved_field(graph, "input")
    _add_approved_field(graph, "total")
    graph.add_edge(_edge("wrong-year", "input", "total", VerificationStatus.REVIEWED, year=2024))
    fact = FactValue("fact-1", "input", Decimal("10"), 2025, FactStatus.VERIFIED)

    plan = GraphExecutionPlanner().plan(graph, "total", 2025, {"input": fact})

    assert plan.status is ExecutionPlanStatus.BLOCKED
    assert any(item.code == "edge_tax_year_mismatch" for item in plan.blockers)
