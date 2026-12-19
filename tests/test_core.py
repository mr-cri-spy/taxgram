from datetime import date
from decimal import Decimal

import pytest

from taxgram.calculations import CalculationSpec, CalculationStatus, DeterministicCalculationEngine
from taxgram.graph import TaxKnowledgeGraph
from taxgram.models import FactStatus, FactValue, SourceRecord, TaxEdge, TaxNode


def test_source_registry_rejects_non_https_and_bad_hash() -> None:
    with pytest.raises(ValueError):
        SourceRecord("s1", "IRS Form", "http://irs.gov/form", "form")
    with pytest.raises(ValueError):
        SourceRecord("s1", "IRS Form", "https://irs.gov/form", "form", content_sha256="bad")


def test_graph_traversal_is_tax_year_filtered_and_provenance_aware() -> None:
    graph = TaxKnowledgeGraph()
    graph.add_node(TaxNode("concept:wages", "TaxConcept", "Wages", 2025, ("irs:1040-2025",)))
    graph.add_node(TaxNode("field:1040:1a", "FormField", "Line 1a", 2025, ("irs:1040-2025",)))
    graph.add_node(TaxNode("field:1040:1z", "FormField", "Line 1z", 2024, ("irs:1040-2024",)))
    graph.add_edge(TaxEdge("e1", "concept:wages", "field:1040:1a", "POPULATES_FIELD", 2025, ("irs:1040-2025",)))
    graph.add_edge(TaxEdge("e2", "concept:wages", "field:1040:1z", "POPULATES_FIELD", 2024, ("irs:1040-2024",)))
    result = graph.upstream("field:1040:1a", tax_year=2025, as_of=date(2025, 12, 31))
    assert {node.node_id for node in result.nodes} == {"concept:wages", "field:1040:1a"}
    assert not graph.validate()


def test_calculation_blocks_missing_instead_of_treating_as_zero() -> None:
    spec = CalculationSpec("calc:wages", 2025, "sum", ("w2:wages", "w2:wages-2"), "concept:wages")
    facts = {"w2:wages": FactValue("f1", "w2:wages", Decimal("50000"), 2025, FactStatus.VERIFIED)}
    result = DeterministicCalculationEngine().execute(spec, facts)
    assert result.status is CalculationStatus.BLOCKED_MISSING_INPUT
    assert result.value is None


def test_calculation_uses_decimal_arithmetic() -> None:
    spec = CalculationSpec("calc:wages", 2025, "sum", ("w2:a", "w2:b"), "concept:wages", 2)
    facts = {
        "w2:a": FactValue("f1", "w2:a", Decimal("100.10"), 2025, FactStatus.VERIFIED),
        "w2:b": FactValue("f2", "w2:b", Decimal("200.20"), 2025, FactStatus.VERIFIED),
    }
    result = DeterministicCalculationEngine().execute(spec, facts)
    assert result.status is CalculationStatus.COMPLETE
    assert result.value == Decimal("300.30")


def test_calculation_blocks_unverified_or_inferred_facts() -> None:
    spec = CalculationSpec("calc:wages", 2025, "sum", ("w2:wages",), "concept:wages")
    facts = {"w2:wages": FactValue("f1", "w2:wages", Decimal("50000"), 2025, FactStatus.UNVERIFIED)}
    result = DeterministicCalculationEngine().execute(spec, facts)
    assert result.status is CalculationStatus.BLOCKED_UNVERIFIED_INPUT
    assert result.value is None


def test_conflicting_fact_cannot_carry_single_numeric_value() -> None:
    fact = FactValue("f1", "w2:wages", None, 2025, FactStatus.CONFLICTING)
    assert fact.value is None
