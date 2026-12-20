from datetime import date
from decimal import Decimal

from taxgram.calculations import CalculationSpec
from taxgram.graph import TaxKnowledgeGraph
from taxgram.models import FactStatus, FactValue, TaxEdge, TaxNode, VerificationStatus
from taxgram.runtime import (
    ReviewedCalculationRule,
    ReviewedGraphCalculationRuntime,
    RuntimeStatus,
)


def _graph() -> TaxKnowledgeGraph:
    graph = TaxKnowledgeGraph()
    for node_id in ("wages", "interest", "income"):
        source_id = f"source:{node_id}"
        graph.add_node(TaxNode(source_id, "IRS_Source", source_id, 2025, (source_id,),
                               {"catalog_status": "reviewed"}))
        graph.add_node(TaxNode(node_id, "FormField", node_id, 2025, (source_id,),
                               {"catalog_status": "reviewed"}))
        graph.add_edge(TaxEdge(
            f"defines:{node_id}", source_id, node_id, "DEFINES_FIELD", 2025, (source_id,),
            verification_status=VerificationStatus.REVIEWED,
        ))
    for dependency in ("wages", "interest"):
        graph.add_edge(TaxEdge(
            f"{dependency}-to-income", dependency, "income", "CALCULATED_FROM", 2025,
            ("irs:1040-instructions:2025",), verification_status=VerificationStatus.REVIEWED,
        ))
    return graph


def _facts() -> dict[str, FactValue]:
    return {
        "wages": FactValue("fact:wages", "wages", Decimal("60000"), 2025,
                           FactStatus.VERIFIED, ("evidence:w2:page1",)),
        "interest": FactValue("fact:interest", "interest", Decimal("500"), 2025,
                              FactStatus.VERIFIED, ("evidence:1099int:page1",)),
    }


def _rule(status: VerificationStatus = VerificationStatus.REVIEWED) -> ReviewedCalculationRule:
    return ReviewedCalculationRule(
        rule_id="rule:income-total",
        version="2025.1",
        spec=CalculationSpec("calc:income-total", 2025, "sum", ("wages", "interest"), "income"),
        source_ids=("irs:1040-instructions:2025",),
        authority_uris=("https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",),
        verification_status=status,
    )


def test_runtime_executes_reviewed_graph_and_returns_lineage() -> None:
    result = ReviewedGraphCalculationRuntime().execute(
        _graph(), "income", 2025, _facts(), {"income": _rule()}, as_of=date(2025, 12, 31)
    )
    assert result.status is RuntimeStatus.COMPLETE
    assert result.value == Decimal("60500")
    assert result.output_fact is not None
    assert set(result.output_fact.evidence_ids) == {
        "evidence:w2:page1", "evidence:1099int:page1"
    }
    assert len(result.trace) == 1
    assert result.trace[0].rule_id == "rule:income-total"
    assert result.trace[0].input_values == (Decimal("60000"), Decimal("500"))
    assert result.trace[0].output_value == Decimal("60500")


def test_runtime_blocks_unreviewed_calculation_rule() -> None:
    result = ReviewedGraphCalculationRuntime().execute(
        _graph(), "income", 2025, _facts(),
        {"income": _rule(VerificationStatus.EXTRACTED)},
    )
    assert result.status is RuntimeStatus.BLOCKED
    assert any(item.code == "unreviewed_calculation_rule" for item in result.blockers)


def test_runtime_blocks_when_calculation_rule_is_missing() -> None:
    result = ReviewedGraphCalculationRuntime().execute(_graph(), "income", 2025, _facts(), {})
    assert result.status is RuntimeStatus.BLOCKED
    assert any(item.code == "missing_calculation_rule" for item in result.blockers)


def test_runtime_blocks_rule_with_different_graph_dependencies() -> None:
    wrong = ReviewedCalculationRule(
        rule_id="rule:wrong",
        version="2025.1",
        spec=CalculationSpec("calc:wrong", 2025, "sum", ("wages",), "income"),
        source_ids=("irs:1040-instructions:2025",),
        authority_uris=("https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",),
        verification_status=VerificationStatus.REVIEWED,
    )
    result = ReviewedGraphCalculationRuntime().execute(
        _graph(), "income", 2025, _facts(), {"income": wrong}
    )
    assert result.status is RuntimeStatus.BLOCKED
    assert any(item.code == "rule_dependency_mismatch" for item in result.blockers)


def test_runtime_blocks_missing_fact_instead_of_assuming_zero() -> None:
    facts = _facts()
    facts.pop("interest")
    result = ReviewedGraphCalculationRuntime().execute(
        _graph(), "income", 2025, facts, {"income": _rule()}
    )
    assert result.status is RuntimeStatus.BLOCKED
    assert result.value is None


def test_runtime_blocks_tax_year_mismatched_rule() -> None:
    wrong = ReviewedCalculationRule(
        rule_id="rule:wrong-year",
        version="2024.1",
        spec=CalculationSpec("calc:wrong-year", 2024, "sum", ("wages", "interest"), "income"),
        source_ids=("irs:1040-instructions:2024",),
        authority_uris=("https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",),
        verification_status=VerificationStatus.REVIEWED,
    )
    result = ReviewedGraphCalculationRuntime().execute(
        _graph(), "income", 2025, _facts(), {"income": wrong}
    )
    assert result.status is RuntimeStatus.BLOCKED
    assert any(item.code == "rule_tax_year_mismatch" for item in result.blockers)


def test_rule_requires_source_and_authority_provenance() -> None:
    import pytest

    with pytest.raises(ValueError, match="at least one source"):
        ReviewedCalculationRule(
            rule_id="rule:no-source",
            version="2025.1",
            spec=CalculationSpec("calc:x", 2025, "sum", ("wages",), "income"),
            source_ids=(),
            authority_uris=("https://www.irs.gov/",),
            verification_status=VerificationStatus.REVIEWED,
        )


def test_rule_validity_window_is_enforced_when_as_of_is_supplied() -> None:
    rule = ReviewedCalculationRule(
        rule_id="rule:future",
        version="2025.1",
        spec=CalculationSpec("calc:income-total", 2025, "sum", ("wages", "interest"), "income"),
        source_ids=("irs:1040-instructions:2025",),
        authority_uris=("https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",),
        verification_status=VerificationStatus.REVIEWED,
        valid_from=date(2026, 1, 1),
    )
    result = ReviewedGraphCalculationRuntime().execute(
        _graph(), "income", 2025, _facts(), {"income": rule}, as_of=date(2025, 12, 31)
    )
    assert result.status is RuntimeStatus.BLOCKED
    assert any(item.code == "rule_not_yet_effective" for item in result.blockers)


def test_runtime_blocks_rule_without_matching_source_provenance() -> None:
    wrong_source = ReviewedCalculationRule(
        rule_id="rule:wrong-source",
        version="2025.1",
        spec=CalculationSpec("calc:income-total", 2025, "sum", ("wages", "interest"), "income"),
        source_ids=("irs:unrelated-publication",),
        authority_uris=("https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",),
        verification_status=VerificationStatus.REVIEWED,
    )
    result = ReviewedGraphCalculationRuntime().execute(
        _graph(), "income", 2025, _facts(), {"income": wrong_source}
    )
    assert result.status is RuntimeStatus.BLOCKED
    assert any(item.code == "rule_source_provenance_mismatch" for item in result.blockers)


def test_runtime_blocks_mixed_units() -> None:
    facts = _facts()
    facts["interest"] = FactValue(
        "fact:interest", "interest", Decimal("500"), 2025,
        FactStatus.VERIFIED, ("evidence:1099int:page1",), unit="EUR",
    )
    result = ReviewedGraphCalculationRuntime().execute(
        _graph(), "income", 2025, facts, {"income": _rule()}
    )
    assert result.status is RuntimeStatus.BLOCKED
    assert any(item.code == "calculation_unit_mismatch" for item in result.blockers)


def test_rule_with_validity_window_requires_as_of_date() -> None:
    rule = ReviewedCalculationRule(
        rule_id="rule:dated",
        version="2025.1",
        spec=CalculationSpec("calc:income-total", 2025, "sum", ("wages", "interest"), "income"),
        source_ids=("irs:1040-instructions:2025",),
        authority_uris=("https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",),
        verification_status=VerificationStatus.REVIEWED,
        valid_from=date(2025, 1, 1),
    )
    result = ReviewedGraphCalculationRuntime().execute(
        _graph(), "income", 2025, _facts(), {"income": rule}
    )
    assert result.status is RuntimeStatus.BLOCKED
    assert any(item.code == "rule_as_of_required" for item in result.blockers)


def test_runtime_executes_reviewed_tax_table_rule_with_row_lineage() -> None:
    from taxgram.calculations import TaxTableRow

    graph = TaxKnowledgeGraph()
    source_id = "irs:form1040-instructions:2025:v1"
    graph.add_node(TaxNode(
        source_id, "IRS_Source", "2025 Instructions for Form 1040", 2025,
        (source_id,), {"catalog_status": "reviewed"},
    ))
    for node_id in ("taxable_income", "income_tax"):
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
        2025, (source_id,), verification_status=VerificationStatus.REVIEWED,
    ))
    row = TaxTableRow(
        "irs-2025-single-42750-42800", 2025, "single",
        Decimal("42750"), Decimal("42800"), Decimal("4895"), source_id,
    )
    rule = ReviewedCalculationRule(
        "rule:2025-form1040-line16", "2025.1",
        CalculationSpec(
            "calc:2025-line16", 2025, "tax_table_lookup", ("taxable_income",),
            "income_tax", filing_status="single", tax_table_rows=(row,),
        ),
        (source_id,),
        ("https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",),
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
                           2025, (source_id,),
                           verification_status=VerificationStatus.REVIEWED))
    row = TaxTableRow("row", 2025, "single", Decimal("42750"), Decimal("42800"),
                      Decimal("4895"), "irs:unapproved-source")
    rule = ReviewedCalculationRule(
        "rule:line16", "2025.1",
        CalculationSpec("calc:line16", 2025, "tax_table_lookup", ("taxable_income",),
                         "income_tax", filing_status="single", tax_table_rows=(row,)),
        (source_id,),
        ("https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",),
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


def test_alex_2025_income_to_form1040_line16_end_to_end() -> None:
    from taxgram.calculations import TaxTableRow

    graph = TaxKnowledgeGraph()
    source_id = "irs:form1040-instructions:2025:v1"
    graph.add_node(TaxNode(
        source_id, "IRS_Source", "2025 Instructions for Form 1040", 2025,
        (source_id,), {"catalog_status": "reviewed"},
    ))
    node_ids = (
        "wages", "interest", "standard_deduction", "overtime_deduction",
        "total_income", "agi", "income_after_standard", "taxable_income", "income_tax",
    )
    for node_id in node_ids:
        graph.add_node(TaxNode(
            node_id, "FormField", node_id, 2025, (source_id,),
            {"catalog_status": "reviewed"},
        ))
        graph.add_edge(TaxEdge(
            f"defines:{node_id}", source_id, node_id, "DEFINES_FIELD", 2025,
            (source_id,), verification_status=VerificationStatus.REVIEWED,
        ))

    dependencies = {
        "total_income": ("wages", "interest"),
        "agi": ("total_income",),
        "income_after_standard": ("agi", "standard_deduction"),
        "taxable_income": ("income_after_standard", "overtime_deduction"),
        "income_tax": ("taxable_income",),
    }
    for target, inputs in dependencies.items():
        for source in inputs:
            graph.add_edge(TaxEdge(
                f"{source}-to-{target}", source, target, "CALCULATED_FROM", 2025,
                (source_id,),
                verification_status=VerificationStatus.REVIEWED,
            ))

    facts = {
        "wages": FactValue(
            "fact:wages", "wages", Decimal("60000"), 2025, FactStatus.VERIFIED,
            ("evidence:w2:box1",),
        ),
        "interest": FactValue(
            "fact:interest", "interest", Decimal("500"), 2025, FactStatus.VERIFIED,
            ("evidence:1099int:box1",),
        ),
        "standard_deduction": FactValue(
            "fact:standard-deduction", "standard_deduction", Decimal("15750"), 2025,
            FactStatus.VERIFIED, ("evidence:irs:2025-standard-deduction",),
        ),
        "overtime_deduction": FactValue(
            "fact:overtime-deduction", "overtime_deduction", Decimal("2000"), 2025,
            FactStatus.VERIFIED, ("evidence:employer:qualified-overtime",),
        ),
    }
    source_ids = ("irs:form1040-instructions:2025:v1",)
    authority_uris = ("https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",)
    rules = {
        "total_income": ReviewedCalculationRule(
            "rule:total-income", "2025.1",
            CalculationSpec("calc:total-income", 2025, "sum", ("wages", "interest"), "total_income"),
            source_ids, authority_uris, VerificationStatus.REVIEWED,
        ),
        "agi": ReviewedCalculationRule(
            "rule:agi", "2025.1",
            CalculationSpec("calc:agi", 2025, "sum", ("total_income",), "agi"),
            source_ids, authority_uris, VerificationStatus.REVIEWED,
        ),
        "income_after_standard": ReviewedCalculationRule(
            "rule:income-after-standard", "2025.1",
            CalculationSpec(
                "calc:income-after-standard", 2025, "subtract",
                ("agi", "standard_deduction"), "income_after_standard",
            ),
            source_ids, authority_uris, VerificationStatus.REVIEWED,
        ),
        "taxable_income": ReviewedCalculationRule(
            "rule:taxable-income", "2025.1",
            CalculationSpec(
                "calc:taxable-income", 2025, "subtract",
                ("income_after_standard", "overtime_deduction"), "taxable_income",
            ),
            source_ids, authority_uris, VerificationStatus.REVIEWED,
        ),
        "income_tax": ReviewedCalculationRule(
            "rule:form1040-line16", "2025.1",
            CalculationSpec(
                "calc:form1040-line16", 2025, "tax_table_lookup", ("taxable_income",),
                "income_tax", filing_status="single",
                tax_table_rows=(TaxTableRow(
                    "irs-2025-single-42750-42800", 2025, "single",
                    Decimal("42750"), Decimal("42800"), Decimal("4895"),
                    "irs:form1040-instructions:2025:v1",
                ),),
            ),
            source_ids, authority_uris, VerificationStatus.REVIEWED,
        ),
    }

    result = ReviewedGraphCalculationRuntime().execute(
        graph, "income_tax", 2025, facts, rules, as_of=date(2025, 12, 31)
    )

    assert result.status is RuntimeStatus.COMPLETE
    assert result.value == Decimal("4895")
    assert [step.output_value for step in result.trace] == [
        Decimal("60500"), Decimal("60500"), Decimal("44750"),
        Decimal("42750"), Decimal("4895"),
    ]
    assert set(result.output_fact.evidence_ids) == {
        "evidence:w2:box1",
        "evidence:1099int:box1",
        "evidence:irs:2025-standard-deduction",
        "evidence:employer:qualified-overtime",
    }
    assert result.trace[-1].lookup_row_id == "irs-2025-single-42750-42800"


def test_runtime_calculates_form1040_lines18_to24_with_explicit_zero_inputs() -> None:
    """Synthetic arithmetic slice; zero facts are explicit, not inferred from missing data."""
    source_id = "irs:form1040-instructions:2025:v1"
    graph = TaxKnowledgeGraph()
    fact_nodes = ("line16", "line17", "line19", "line20", "line23")
    calculated = {
        "line18": ("line16", "line17"),
        "line21": ("line19", "line20"),
        "line22": ("line18", "line21"),
        "line24": ("line22", "line23"),
    }
    all_nodes = (*fact_nodes, *calculated.keys())
    graph.add_node(TaxNode(
        source_id, "IRS_Source", "2025 Form 1040 instructions", 2025,
        (source_id,), {"catalog_status": "reviewed"},
    ))
    for node_id in all_nodes:
        graph.add_node(TaxNode(
            node_id, "FormField", node_id, 2025, (source_id,),
            {"catalog_status": "reviewed"},
        ))
        graph.add_edge(TaxEdge(
            f"defines:{node_id}", source_id, node_id, "DEFINES_FIELD", 2025,
            (source_id,), verification_status=VerificationStatus.REVIEWED,
        ))
    for output, dependencies in calculated.items():
        for dependency in dependencies:
            graph.add_edge(TaxEdge(
                f"{dependency}-to-{output}", dependency, output, "CALCULATED_FROM",
                2025, (source_id,), verification_status=VerificationStatus.REVIEWED,
            ))

    facts = {
        "line16": FactValue(
            "fact:line16", "line16", Decimal("4895"), 2025,
            FactStatus.VERIFIED, ("evidence:tax-table:line16",),
        ),
        "line17": FactValue(
            "fact:line17", "line17", Decimal("0"), 2025,
            FactStatus.VERIFIED, ("evidence:scenario:no-schedule2-line3",),
        ),
        "line19": FactValue(
            "fact:line19", "line19", Decimal("0"), 2025,
            FactStatus.VERIFIED, ("evidence:scenario:no-credit",),
        ),
        "line20": FactValue(
            "fact:line20", "line20", Decimal("0"), 2025,
            FactStatus.VERIFIED, ("evidence:scenario:no-schedule3-credit",),
        ),
        "line23": FactValue(
            "fact:line23", "line23", Decimal("0"), 2025,
            FactStatus.VERIFIED, ("evidence:scenario:no-other-taxes",),
        ),
    }
    operations = {
        "line18": ("sum", ("line16", "line17")),
        "line21": ("sum", ("line19", "line20")),
        "line22": ("subtract_floor_zero", ("line18", "line21")),
        "line24": ("sum", ("line22", "line23")),
    }
    rules = {
        output: ReviewedCalculationRule(
            f"rule:{output}", "2025.1",
            CalculationSpec(
                f"calc:{output}", 2025, operation, dependencies, output
            ),
            (source_id,), ("https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",),
            VerificationStatus.REVIEWED,
        )
        for output, (operation, dependencies) in operations.items()
    }

    result = ReviewedGraphCalculationRuntime().execute(
        graph, "line24", 2025, facts, rules
    )
    assert result.status is RuntimeStatus.COMPLETE
    assert result.value == Decimal("4895")
    assert [step.node_id for step in result.trace] == [
        "line18", "line21", "line22", "line24"
    ]
    assert result.output_fact is not None
    assert "evidence:tax-table:line16" in result.output_fact.evidence_ids
    assert "evidence:scenario:no-other-taxes" in result.output_fact.evidence_ids

    incomplete_facts = dict(facts)
    incomplete_facts.pop("line23")
    blocked = ReviewedGraphCalculationRuntime().execute(
        graph, "line24", 2025, incomplete_facts, rules
    )
    assert blocked.status is RuntimeStatus.BLOCKED
    assert blocked.value is None
    assert any(item.code == "missing_input" for item in blocked.blockers)
