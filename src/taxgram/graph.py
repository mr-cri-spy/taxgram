"""Typed tax graph with provenance-aware, tax-year-filtered traversal."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import date

from .models import TaxEdge, TaxNode, VerificationStatus


@dataclass(frozen=True, slots=True)
class TraversalResult:
    target: str
    nodes: tuple[TaxNode, ...]
    edges: tuple[TaxEdge, ...]
    missing_dependencies: tuple[str, ...]


class TaxKnowledgeGraph:
    """In-memory graph adapter; persistence is intentionally a separate boundary."""

    def __init__(self) -> None:
        self._nodes: dict[str, TaxNode] = {}
        self._edges: dict[str, TaxEdge] = {}

    @property
    def nodes(self) -> tuple[TaxNode, ...]:
        return tuple(self._nodes.values())

    @property
    def edges(self) -> tuple[TaxEdge, ...]:
        return tuple(self._edges.values())

    def add_node(self, node: TaxNode) -> None:
        if node.node_id in self._nodes:
            raise ValueError(f"duplicate node: {node.node_id}")
        self._nodes[node.node_id] = node

    def add_edge(self, edge: TaxEdge) -> None:
        if edge.edge_id in self._edges:
            raise ValueError(f"duplicate edge: {edge.edge_id}")
        if edge.source not in self._nodes or edge.target not in self._nodes:
            raise ValueError("both edge endpoints must exist before adding an edge")
        self._edges[edge.edge_id] = edge

    def upstream(
        self,
        target: str,
        tax_year: int | None = None,
        as_of: date | None = None,
        include_unreviewed: bool = False,
    ) -> TraversalResult:
        if target not in self._nodes:
            raise KeyError(target)
        active = [
            edge for edge in self._edges.values()
            if (include_unreviewed or edge.verification_status is VerificationStatus.REVIEWED)
            and (edge.tax_year is None or tax_year is None or edge.tax_year == tax_year)
            and (as_of is None or edge.valid_from is None or edge.valid_from <= as_of)
            and (as_of is None or edge.valid_to is None or as_of <= edge.valid_to)
        ]
        incoming: dict[str, list[TaxEdge]] = {}
        for edge in active:
            incoming.setdefault(edge.target, []).append(edge)
        queue = deque([target])
        visited = {target}
        ordered_nodes: list[str] = []
        ordered_edges: list[TaxEdge] = []
        while queue:
            current = queue.popleft()
            ordered_nodes.append(current)
            for edge in incoming.get(current, []):
                ordered_edges.append(edge)
                if edge.source not in visited:
                    visited.add(edge.source)
                    queue.append(edge.source)
        node_values = tuple(self._nodes[node_id] for node_id in ordered_nodes)
        return TraversalResult(target, node_values, tuple(ordered_edges), ())

    def validate(self) -> list[str]:
        errors: list[str] = []
        for edge in self._edges.values():
            if edge.source not in self._nodes or edge.target not in self._nodes:
                errors.append(f"dangling edge: {edge.edge_id}")
            if not edge.source_ids:
                errors.append(f"edge missing provenance: {edge.edge_id}")
        for node in self._nodes.values():
            if node.kind in {"TaxRule", "FormField", "TaxConcept", "Calculation"} and not node.source_ids:
                errors.append(f"{node.kind} missing provenance: {node.node_id}")
        return errors
