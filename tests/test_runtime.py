"""Reviewed-rule runtime that executes deterministic calculations over a ready graph plan.

The runtime never executes a candidate graph edge or an unreviewed calculation rule.
It is intentionally small: rule specifications are registered by a trusted caller after
human review, and every output carries the input facts and authority metadata.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Mapping

from .calculations import CalculationSpec, CalculationStatus, DeterministicCalculationEngine
from .execution import ExecutionBlocker, ExecutionPlanStatus, GraphExecutionPlanner
from .graph import TaxKnowledgeGraph
from .models import FactStatus, FactValue, TaxEdge, VerificationStatus


class RuntimeStatus(StrEnum):
    COMPLETE = "complete"
    BLOCKED = "blocked"
    CYCLE = "cycle"


@dataclass(frozen=True, slots=True)
class ReviewedCalculationRule:
    """Immutable, human-reviewed calculation rule bound to one graph output node."""

    rule_id: str
    version: str
    spec: CalculationSpec
    source_ids: tuple[str, ...]
    authority_uris: tuple[str, ...]
    verification_status: VerificationStatus
    valid_from: date | None = None
    valid_to: date | None = None

    def __post_init__(self) -> None:
        if not self.rule_id.strip() or not self.version.strip():
            raise ValueError("rule_id and version must not be blank")
        if not self.source_ids:
            raise ValueError("a calculation rule must cite at least one source")
        if not self.authority_uris:
            raise ValueError("a calculation rule must cite at least one authority URI")
        if any(not uri.startswith("https://") for uri in self.authority_uris):
            raise ValueError("authority URIs must use HTTPS")
        if self.valid_from and self.valid_to and self.valid_to < self.valid_from:
            raise ValueError("valid_to cannot precede valid_from")
        if len(set(self.spec.input_concepts)) != len(self.spec.input_concepts):
            raise ValueError("calculation inputs must be unique")


@dataclass(frozen=True, slots=True)
class ExecutionTraceStep:
    node_id: str
    rule_id: str
    rule_version: str
    source_ids: tuple[str, ...]
    authority_uris: tuple[str, ...]
    input_fact_ids: tuple[str, ...]
    input_values: tuple[Decimal, ...]
    output_fact_id: str
    output_value: Decimal
    operation: str


@dataclass(frozen=True, slots=True)
class GraphCalculationResult:
    target: str
    tax_year: int
    status: RuntimeStatus
    value: Decimal | None
    output_fact: FactValue | None
    trace: tuple[ExecutionTraceStep, ...]
    blockers: tuple[ExecutionBlocker, ...]


class ReviewedGraphCalculationRuntime:
    """Execute a ready graph plan using only reviewed, year-applicable rules."""

    def __init__(
        self,
        planner: GraphExecutionPlanner | None = None,
        engine: DeterministicCalculationEngine | None = None,
    ) -> None:
        self.planner = planner or GraphExecutionPlanner()
        self.engine = engine or DeterministicCalculationEngine()

    def execute(
        self,
        graph: TaxKnowledgeGraph,
        target: str,
        tax_year: int,
        facts: Mapping[str, FactValue],
        rules: Mapping[str, ReviewedCalculationRule],
        *,
        as_of: date | None = None,
    ) -> GraphCalculationResult:
        plan = self.planner.plan(graph, target, tax_year, facts)
        if plan.status is not ExecutionPlanStatus.READY:
            status = (
                RuntimeStatus.CYCLE
                if plan.status is ExecutionPlanStatus.CYCLE
                else RuntimeStatus.BLOCKED
            )
            return GraphCalculationResult(target, tax_year, status, None, None, (), plan.blockers)

        nodes = {node.node_id: node for node in graph.nodes}
        incoming: dict[str, list[str]] = {}
        incoming_edges: dict[str, list[TaxEdge]] = {}
        for edge in graph.edges:
            if (
                edge.relationship == "CALCULATED_FROM"
                and edge.verification_status is VerificationStatus.REVIEWED
            ):
                incoming.setdefault(edge.target, []).append(edge.source)
                incoming_edges.setdefault(edge.target, []).append(edge)

        available: dict[str, FactValue] = dict(facts)
        trace: list[ExecutionTraceStep] = []
        blockers: list[ExecutionBlocker] = []

        for node_id in plan.evaluation_order:
            dependencies = incoming.get(node_id, [])
            if not dependencies:
                fact = available.get(node_id)
                if fact is None:
                    blockers.append(ExecutionBlocker(
                        "missing_input", node_id,
                        "No verified fact is available for this graph input.",
                    ))
                elif fact.status is not FactStatus.VERIFIED or fact.tax_year != tax_year:
                    blockers.append(ExecutionBlocker(
                        "unusable_input", node_id,
                        "Graph input must be a verified fact for the requested tax year.",
                    ))
                continue

            rule = rules.get(node_id)
            if rule is None:
                blockers.append(ExecutionBlocker(
                    "missing_calculation_rule", node_id,
                    "No reviewed calculation rule is registered for this output node.",
                ))
                continue
            if rule.verification_status is not VerificationStatus.REVIEWED:
                blockers.append(ExecutionBlocker(
                    "unreviewed_calculation_rule", node_id,
                    "Calculation rule has not been explicitly reviewed and approved.",
                ))
                continue
            if rule.spec.tax_year != tax_year:
                blockers.append(ExecutionBlocker(
                    "rule_tax_year_mismatch", node_id,
                    (
                        f"Rule tax year {rule.spec.tax_year} does not match requested "
                        f"tax year {tax_year}."
                    ),
                ))
                continue
            if (rule.valid_from or rule.valid_to) and as_of is None:
                blockers.append(ExecutionBlocker(
                    "rule_as_of_required", node_id,
                    "An as-of date is required to evaluate this rule's validity window.",
                ))
                continue
            if rule.valid_from and as_of and as_of < rule.valid_from:
                blockers.append(ExecutionBlocker(
                    "rule_not_yet_effective", node_id,
                    "Calculation rule is not yet effective as of the requested date.",
                ))
                continue
            if rule.valid_to and as_of and as_of > rule.valid_to:
                blockers.append(ExecutionBlocker(
                    "rule_expired", node_id,
                    "Calculation rule is no longer effective as of the requested date.",
                ))
                continue
            if rule.spec.output_concept != node_id:
                blockers.append(ExecutionBlocker(
                    "rule_output_mismatch", node_id,
                    "Calculation rule output concept does not match its graph output node.",
                ))
                continue
            if set(rule.spec.input_concepts) != set(dependencies):
                blockers.append(ExecutionBlocker(
                    "rule_dependency_mismatch", node_id,
                    "Calculation rule inputs do not exactly match reviewed graph dependencies.",
                ))
                continue
            declared_sources = set(nodes[node_id].source_ids)
            for dependency_edge in incoming_edges.get(node_id, []):
                declared_sources.update(dependency_edge.source_ids)
            if not set(rule.source_ids).issubset(declared_sources):
                blockers.append(ExecutionBlocker(
                    "rule_source_provenance_mismatch", node_id,
                    (
                        ("Rule source IDs are not present on the output node or its "
                         "reviewed dependency edges.")
                    ),
                ))
                continue

            input_facts = [available.get(dependency) for dependency in rule.spec.input_concepts]
            if any(fact is None for fact in input_facts):
                blockers.append(ExecutionBlocker(
                    "missing_calculation_input", node_id,
                    "One or more reviewed graph dependencies have no available fact value.",
                ))
                continue
            typed_inputs = {
                concept: fact
                for concept, fact in zip(rule.spec.input_concepts, input_facts)
                if fact is not None
            }
            resolved_inputs = [typed_inputs[concept] for concept in rule.spec.input_concepts]
            if len({fact.unit for fact in resolved_inputs}) > 1:
                blockers.append(ExecutionBlocker(
                    "calculation_unit_mismatch", node_id,
                    "Calculation inputs use different units and cannot be combined by this rule.",
                ))
                continue

            result = self.engine.execute(rule.spec, typed_inputs)
            if result.status is not CalculationStatus.COMPLETE or result.value is None:
                blockers.append(ExecutionBlocker(
                    f"calculation_{result.status.value}", node_id, result.explanation,
                ))
                continue
            evidence_ids = tuple(sorted({evidence_id for fact in resolved_inputs
                                         for evidence_id in fact.evidence_ids}))
            fact_id = "calculated-fact:" + hashlib.sha256(
                (rule.rule_id + "|" + rule.version + "|" +
                 "|".join(fact.fact_id for fact in resolved_inputs)).encode()
            ).hexdigest()
            output_fact = FactValue(
                fact_id=fact_id,
                concept_id=node_id,
                value=result.value,
                tax_year=tax_year,
                status=FactStatus.VERIFIED,
                evidence_ids=evidence_ids,
                unit=resolved_inputs[0].unit if resolved_inputs else "USD",
            )
            available[node_id] = output_fact
            trace.append(ExecutionTraceStep(
                node_id=node_id,
                rule_id=rule.rule_id,
                rule_version=rule.version,
                source_ids=rule.source_ids,
                authority_uris=rule.authority_uris,
                input_fact_ids=tuple(fact.fact_id for fact in resolved_inputs),
                input_values=tuple(
                    fact.value for fact in resolved_inputs if fact.value is not None
                ),
                output_fact_id=fact_id,
                output_value=result.value,
                operation=rule.spec.operation,
            ))

        if blockers:
            return GraphCalculationResult(target, tax_year, RuntimeStatus.BLOCKED, None, None,
                                          tuple(trace), tuple(blockers))
        output = available.get(target)
        if output is None or output.status is not FactStatus.VERIFIED or output.value is None:
            blocker = ExecutionBlocker(
                "missing_target_value", target,
                "Execution completed without a verified target value.",
            )
            return GraphCalculationResult(target, tax_year, RuntimeStatus.BLOCKED, None, None,
                                          tuple(trace), (blocker,))
        return GraphCalculationResult(target, tax_year, RuntimeStatus.COMPLETE, output.value,
                                      output, tuple(trace), ())


def test_runtime_executes_reviewed_tax_table_rule_with_row_lineage() -> None:
    from taxgram.calculations import TaxTableRow

    graph = TaxKnowledgeGraph()
    for node_id in ("taxable_income", "income_tax"):
        source_id = f"source:{node_id}"
        graph.add_node(TaxNode(
            source_id, "IRS_Source", source_id, 2025, (source_id,),
            {"catalog_status": "reviewed"},
        ))
        graph.add_node(TaxNode(
            node_id, "FormField", node_id, 2025, (source_id,),
            {"catalog_status": "reviewed"},
        ))
        graph.add_edge(TaxEdge(
            f"defines:{node_id}", source_id, node_id, "DEFINES_FIELD", 2025,
            (source_id,), verification_status=VerificationStatus.REVIEWED,
        ))
    graph.add_edge(TaxEdge(
        "taxable-income-to-line16", "taxable_income", "income_tax", "CALCULATED_FROM",
        2025, ("irs:instructions1040:2025",),
        verification_status=VerificationStatus.REVIEWED,
    ))
    row = TaxTableRow(
        "irs-2025-single-42750-42800", 2025, "single",
        Decimal("42750"), Decimal("42800"), Decimal("4895"),
        "irs:instructions1040:2025",
    )
    rule = ReviewedCalculationRule(
        "rule:2025-form1040-line16", "2025.1",
        CalculationSpec(
            "calc:2025-line16", 2025, "tax_table_lookup", ("taxable_income",),
            "income_tax", filing_status="single", tax_table_rows=(row,),
        ),
        ("irs:instructions1040:2025",),
        ("https://www.irs.gov/instructions/i1040gi",),
        VerificationStatus.REVIEWED,
    )
    fact = FactValue(
        "fact:alex-taxable-income", "taxable_income", Decimal("42750"), 2025,
        FactStatus.VERIFIED, ("evidence:alex-return-workpaper",),
    )

    result = ReviewedGraphCalculationRuntime().execute(
        graph, "income_tax", 2025, {"taxable_income": fact},
        {"income_tax": rule}, as_of=date(2025, 12, 31),
    )

    assert result.status is RuntimeStatus.COMPLETE
    assert result.value == Decimal("4895")
    assert result.trace[0].lookup_row_id == "irs-2025-single-42750-42800"
    assert result.trace[0].input_fact_ids == ("fact:alex-taxable-income",)


def test_runtime_blocks_tax_table_rows_without_approved_source() -> None:
    from taxgram.calculations import TaxTableRow

    graph = TaxKnowledgeGraph()
    for node_id in ("taxable_income", "income_tax"):
        source_id = f"source:{node_id}"
        graph.add_node(TaxNode(source_id, "IRS_Source", source_id, 2025, (source_id,),
                               {"catalog_status": "reviewed"}))
        graph.add_node(TaxNode(node_id, "FormField", node_id, 2025, (source_id,),
                               {"catalog_status": "reviewed"}))
        graph.add_edge(TaxEdge(f"defines:{node_id}", source_id, node_id, "DEFINES_FIELD", 2025,
                               (source_id,), verification_status=VerificationStatus.REVIEWED))
    graph.add_edge(TaxEdge("dependency", "taxable_income", "income_tax", "CALCULATED_FROM",
                           2025, ("irs:instructions1040:2025",),
                           verification_status=VerificationStatus.REVIEWED))
    row = TaxTableRow("row", 2025, "single", Decimal("42750"), Decimal("42800"),
                      Decimal("4895"), "irs:unapproved-source")
    rule = ReviewedCalculationRule(
        "rule:line16", "2025.1",
        CalculationSpec("calc:line16", 2025, "tax_table_lookup", ("taxable_income",),
                         "income_tax", filing_status="single", tax_table_rows=(row,)),
        ("irs:instructions1040:2025",),
        ("https://www.irs.gov/instructions/i1040gi",),
        VerificationStatus.REVIEWED,
    )
    fact = FactValue("fact:taxable-income", "taxable_income", Decimal("42750"), 2025,
                     FactStatus.VERIFIED, ("evidence:alex",))

    result = ReviewedGraphCalculationRuntime().execute(
        graph, "income_tax", 2025, {"taxable_income": fact},
        {"income_tax": rule}, as_of=date(2025, 12, 31),
    )

    assert result.status is RuntimeStatus.BLOCKED
    assert any(item.code == "tax_table_source_unapproved" for item in result.blockers)
