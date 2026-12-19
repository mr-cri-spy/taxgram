"""Fail-closed execution planning over the reviewed portion of the tax graph.

This module deliberately plans execution; it does not calculate tax amounts. Candidate
edges and extracted form catalogs are never promoted to executable rules implicitly.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Mapping

from .graph import TaxKnowledgeGraph
from .models import FactStatus, FactValue, TaxEdge, VerificationStatus


class ExecutionPlanStatus(StrEnum):
    READY = "ready"
    BLOCKED = "blocked"
    CYCLE = "cycle"


@dataclass(frozen=True, slots=True)
class ExecutionBlocker:
    code: str
    node_id: str
    message: str
    edge_id: str | None = None


@dataclass(frozen=True, slots=True)
class GraphExecutionPlan:
    target: str
    tax_year: int
    status: ExecutionPlanStatus
    evaluation_order: tuple[str, ...]
    required_fact_ids: tuple[str, ...]
    dependency_edges: tuple[str, ...]
    blockers: tuple[ExecutionBlocker, ...]


class GraphExecutionPlanner:
    """Build a topological plan using reviewed calculation edges only."""

    def plan(
        self,
        graph: TaxKnowledgeGraph,
        target: str,
        tax_year: int,
        facts: Mapping[str, FactValue],
    ) -> GraphExecutionPlan:
        if target not in {node.node_id for node in graph.nodes}:
            raise KeyError(target)

        nodes = {node.node_id: node for node in graph.nodes}
        incoming: dict[str, list[TaxEdge]] = {}
        for edge in graph.edges:
            if edge.relationship == "CALCULATED_FROM":
                incoming.setdefault(edge.target, []).append(edge)

        order: list[str] = []
        required_fact_ids: list[str] = []
        dependency_edges: list[str] = []
        blockers: list[ExecutionBlocker] = []
        visiting: set[str] = set()
        visited: set[str] = set()
        found_cycle = False

        def visit(node_id: str) -> None:
            nonlocal found_cycle
            if node_id in visited:
                return
            if node_id in visiting:
                found_cycle = True
                blockers.append(ExecutionBlocker(
                    "dependency_cycle", node_id,
                    f"Calculation dependency cycle reaches {node_id}.",
                ))
                return

            node = nodes[node_id]
            visiting.add(node_id)
            if node.tax_year is not None and node.tax_year != tax_year:
                blockers.append(ExecutionBlocker(
                    "tax_year_mismatch", node_id,
                    f"Node tax year {node.tax_year} does not match requested tax year {tax_year}.",
                ))

            catalog_status = node.attributes.get("catalog_status")
            if node.kind == "FormField" and catalog_status != "reviewed":
                blockers.append(ExecutionBlocker(
                    "unreviewed_field_catalog", node_id,
                    f"Field catalog is not approved for execution (status: {catalog_status or 'unspecified'}).",
                ))

            # A field requires an explicit, reviewed source definition. Absence
            # of an approval edge is a blocker, never an implicit approval.
            source_edges = [
                edge for edge in graph.edges
                if edge.target == node_id and edge.relationship == "DEFINES_FIELD"
            ]
            if node.kind == "FormField" and not source_edges:
                blockers.append(ExecutionBlocker(
                    "missing_source_definition", node_id,
                    "No source-to-field definition is recorded for this field.",
                ))
            for source_edge in source_edges:
                if source_edge.tax_year is not None and source_edge.tax_year != tax_year:
                    blockers.append(ExecutionBlocker(
                        "edge_tax_year_mismatch", node_id,
                        f"Source-definition edge tax year {source_edge.tax_year} does not match {tax_year}.",
                        source_edge.edge_id,
                    ))
                if source_edge.verification_status is not VerificationStatus.REVIEWED:
                    blockers.append(ExecutionBlocker(
                        "unreviewed_source_definition", node_id,
                        "The source-to-field definition has not been reviewed.",
                        source_edge.edge_id,
                    ))
                source_node = nodes[source_edge.source]
                if source_node.tax_year is not None and source_node.tax_year != tax_year:
                    blockers.append(ExecutionBlocker(
                        "source_tax_year_mismatch", source_node.node_id,
                        f"IRS source tax year {source_node.tax_year} does not match {tax_year}.",
                        source_edge.edge_id,
                    ))
                if source_node.attributes.get("catalog_status") != "reviewed":
                    blockers.append(ExecutionBlocker(
                        "unreviewed_source_catalog", source_node.node_id,
                        "The IRS source catalog has not been approved for execution.",
                        source_edge.edge_id,
                    ))

            candidates = incoming.get(node_id, [])
            reviewed = [
                edge for edge in candidates
                if edge.verification_status is VerificationStatus.REVIEWED
            ]
            unreviewed = [
                edge for edge in candidates
                if edge.verification_status is not VerificationStatus.REVIEWED
            ]
            for edge in candidates:
                if edge.tax_year is not None and edge.tax_year != tax_year:
                    blockers.append(ExecutionBlocker(
                        "edge_tax_year_mismatch", node_id,
                        f"Calculation edge tax year {edge.tax_year} does not match {tax_year}.",
                        edge.edge_id,
                    ))
                source_node = nodes[edge.source]
                if source_node.tax_year is not None and source_node.tax_year != tax_year:
                    blockers.append(ExecutionBlocker(
                        "dependency_tax_year_mismatch", source_node.node_id,
                        f"Dependency node tax year {source_node.tax_year} does not match {tax_year}.",
                        edge.edge_id,
                    ))
            for edge in unreviewed:
                blockers.append(ExecutionBlocker(
                    "unreviewed_calculation_edge", node_id,
                    "A candidate calculation dependency is not approved for execution.",
                    edge.edge_id,
                ))

            if not candidates:
                fact = facts.get(node_id)
                if fact is None or fact.status is FactStatus.MISSING:
                    blockers.append(ExecutionBlocker(
                        "missing_input", node_id, "No input fact was supplied for this dependency.",
                    ))
                elif fact.status is FactStatus.UNKNOWN:
                    blockers.append(ExecutionBlocker(
                        "unknown_input", node_id, "Input fact is explicitly unknown.",
                    ))
                elif fact.status is FactStatus.CONFLICTING:
                    blockers.append(ExecutionBlocker(
                        "conflicting_input", node_id, "Input fact has unresolved conflicting evidence.",
                    ))
                elif fact.status is FactStatus.NOT_APPLICABLE:
                    blockers.append(ExecutionBlocker(
                        "applicability_unresolved", node_id,
                        "Input applicability has not been resolved.",
                    ))
                elif fact.status is not FactStatus.VERIFIED:
                    blockers.append(ExecutionBlocker(
                        "unverified_input", node_id, "Input fact is not verified.",
                    ))
                else:
                    if fact.tax_year != tax_year:
                        blockers.append(ExecutionBlocker(
                            "fact_tax_year_mismatch", node_id,
                            f"Fact tax year {fact.tax_year} does not match requested tax year {tax_year}.",
                        ))
                    else:
                        required_fact_ids.append(fact.fact_id)
            else:
                # Never fall back to a candidate edge as though it did not exist.
                for edge in reviewed:
                    dependency_edges.append(edge.edge_id)
                    visit(edge.source)

            visiting.remove(node_id)
            visited.add(node_id)
            order.append(node_id)

        visit(target)
        status = (
            ExecutionPlanStatus.CYCLE if found_cycle
            else ExecutionPlanStatus.BLOCKED if blockers
            else ExecutionPlanStatus.READY
        )
        return GraphExecutionPlan(
            target=target,
            tax_year=tax_year,
            status=status,
            evaluation_order=tuple(order),
            required_fact_ids=tuple(dict.fromkeys(required_fact_ids)),
            dependency_edges=tuple(dict.fromkeys(dependency_edges)),
            blockers=tuple(blockers),
        )
