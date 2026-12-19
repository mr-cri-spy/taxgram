from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from taxgram.calculations import CalculationSpec, CalculationStatus, DeterministicCalculationEngine
from taxgram.graph import TaxKnowledgeGraph
from taxgram.models import FactStatus, FactValue, SourceRecord, TaxEdge, TaxNode, VerificationStatus
from taxgram.sources import SourceRegistry, SourceReviewEvent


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


def test_source_registry_requires_hash_and_review_before_use() -> None:
    source = SourceRecord(
        "irs:form1040:2025", "Form 1040 (2025)", "https://www.irs.gov/pub/irs-prior/f1040--2025.pdf",
        "form", (2025,), retrieved_at=datetime(2026, 12, 19, tzinfo=UTC), content_sha256="a" * 64,
    )
    registry = SourceRegistry()
    registry.register(source)
    assert not registry.is_usable(source.source_id, 2025)
    events = [
        ("e1", VerificationStatus.EXTRACTED),
        ("e2", VerificationStatus.SOURCE_VERIFIED),
        ("e3", VerificationStatus.REVIEWED),
    ]
    for event_id, status in events:
        registry.record_review(SourceReviewEvent(event_id, source.source_id, status, "reviewer", "checked source metadata", datetime(2026, 12, 19, tzinfo=UTC)))
    assert registry.is_usable(source.source_id, 2025)
    assert len(registry.events) == 3


def test_source_registry_rejects_skipped_review_state() -> None:
    registry = SourceRegistry()
    registry.register(SourceRecord("s2", "IRS Publication", "https://www.irs.gov/pub/irs-pdf/p17.pdf", "publication", (2025,)))
    event = SourceReviewEvent("e-review", "s2", VerificationStatus.REVIEWED, "reviewer", "not yet source verified", datetime(2026, 12, 19, tzinfo=UTC))
    with pytest.raises(ValueError, match="invalid source status transition"):
        registry.record_review(event)
