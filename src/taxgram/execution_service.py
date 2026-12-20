"""Execution service that resolves approved persisted rules before graph calculation."""
from __future__ import annotations

from datetime import date
from typing import Mapping

from .execution import ExecutionPlanStatus
from .graph import TaxKnowledgeGraph
from .models import FactValue, VerificationStatus
from .rule_registry import SQLAlchemyCalculationRuleRepository
from .runtime import GraphCalculationResult, ReviewedGraphCalculationRuntime


class PersistedGraphExecutionService:
    """Execute a graph using only rules loaded from the governed persistent registry.

    This is an application-service boundary, not an HTTP endpoint or an authorization
    boundary. Callers must enforce tenant/taxpayer authorization before supplying facts.
    """

    def __init__(
        self,
        rule_repository: SQLAlchemyCalculationRuleRepository,
        runtime: ReviewedGraphCalculationRuntime | None = None,
    ) -> None:
        self.rule_repository = rule_repository
        self.runtime = runtime or ReviewedGraphCalculationRuntime()

    def execute(
        self,
        graph: TaxKnowledgeGraph,
        target: str,
        tax_year: int,
        facts: Mapping[str, FactValue],
        *,
        as_of: date | None = None,
    ) -> GraphCalculationResult:
        plan = self.runtime.planner.plan(graph, target, tax_year, facts)
        if plan.status is not ExecutionPlanStatus.READY:
            return self.runtime.execute(graph, target, tax_year, facts, {}, as_of=as_of)

        planned_nodes = set(plan.evaluation_order)
        output_node_ids = tuple(dict.fromkeys(
            edge.target
            for edge in graph.edges
            if edge.relationship == "CALCULATED_FROM"
            and edge.target in planned_nodes
            and edge.verification_status is VerificationStatus.REVIEWED
        ))
        approved_rules = self.rule_repository.load_approved_rules(output_node_ids, tax_year)
        return self.runtime.execute(
            graph, target, tax_year, facts, approved_rules, as_of=as_of
        )
