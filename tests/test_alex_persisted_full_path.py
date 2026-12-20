from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import create_engine

from taxgram.calculations import CalculationSpec, TaxTableRow
from taxgram.execution_service import PersistedGraphExecutionService
from taxgram.graph import TaxKnowledgeGraph
from taxgram.models import (
    FactStatus,
    FactValue,
    SourceRecord,
    TaxEdge,
    TaxNode,
    VerificationStatus,
)
from taxgram.persistence import SQLAlchemySourceRepository, create_schema
from taxgram.rule_registry import (
    CalculationRuleRecord,
    CalculationRuleReviewEvent,
    RuleDecision,
    SQLAlchemyCalculationRuleRepository,
)
from taxgram.runtime import RuntimeStatus
from taxgram.sources import SourceReviewEvent


SOURCE_ID = "irs:form1040-instructions:2025:v1"
AUTHORITY_URI = "https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf"


def test_alex_2025_persisted_graph_runs_from_evidence_facts_to_form1040_line24() -> None:
    """Full synthetic Alex path through persisted approvals and deterministic execution."""
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    create_schema(engine)
    source_repository = SQLAlchemySourceRepository(engine)
    rule_repository = SQLAlchemyCalculationRuleRepository(engine)
    now = datetime(2026, 12, 20, 10, 0, tzinfo=UTC)

    source_repository.register(SourceRecord(
        source_id=SOURCE_ID,
        title="Instructions for Form 1040 (2025)",
        uri="https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",
        category="instructions",
        tax_years=(2025,),
        retrieved_at=now,
        content_sha256="a" * 64,
    ))
    for index, status in enumerate((
        VerificationStatus.EXTRACTED,
        VerificationStatus.SOURCE_VERIFIED,
        VerificationStatus.REVIEWED,
    )):
        source_repository.record_review(SourceReviewEvent(
            event_id=f"alex-irs-source-review-{index}",
            source_id=SOURCE_ID,
            status=status,
            reviewer="synthetic-tax-domain-reviewer",
            rationale=f"Test fixture source review: {status.value}",
            recorded_at=now.replace(minute=now.minute + index + 1),
        ))

    fact_values = {
        "wages": ("60000", "evidence:w2:box1"),
        "interest": ("500", "evidence:1099int:box1"),
        "adjustments": ("0", "evidence:scenario:no-adjustments"),
        "standard_deduction": ("15750", "evidence:irs:2025-standard-deduction"),
        "qbi_deduction": ("0", "evidence:scenario:no-qbi-deduction"),
        "overtime_deduction": ("2000", "evidence:employer:qualified-overtime-premium"),
        "line17": ("0", "evidence:scenario:no-schedule2-line3"),
        "line19": ("0", "evidence:scenario:no-child-dependent-credit"),
        "line20": ("0", "evidence:scenario:no-schedule3-credit"),
        "line23": ("0", "evidence:scenario:no-other-taxes"),
    }
    facts = {
        concept: FactValue(
            fact_id=f"fact:{concept}",
            concept_id=concept,
            value=Decimal(value),
            tax_year=2025,
            status=FactStatus.VERIFIED,
            evidence_ids=(evidence_id,),
        )
        for concept, (value, evidence_id) in fact_values.items()
    }

    graph = TaxKnowledgeGraph()
    node_ids = (
        *fact_values.keys(),
        "line9",
        "line11a",
        "line14",
        "line15",
        "line16",
        "line18",
        "line21",
        "line22",
        "line24",
    )
    graph.add_node(TaxNode(
        SOURCE_ID, "IRS_Source", "2025 Instructions for Form 1040", 2025,
        (SOURCE_ID,), {"catalog_status": "reviewed"},
    ))
    for node_id in node_ids:
        graph.add_node(TaxNode(
            node_id, "FormField", node_id, 2025, (SOURCE_ID,),
            {"catalog_status": "reviewed"},
        ))
        graph.add_edge(TaxEdge(
            f"defines:{node_id}", SOURCE_ID, node_id, "DEFINES_FIELD", 2025,
            (SOURCE_ID,), verification_status=VerificationStatus.REVIEWED,
        ))

    operations = {
        "line9": ("sum", ("wages", "interest")),
        "line11a": ("subtract", ("line9", "adjustments")),
        "line14": ("sum", ("standard_deduction", "qbi_deduction", "overtime_deduction")),
        "line15": ("subtract_floor_zero", ("line11a", "line14")),
        "line16": ("tax_table_lookup", ("line15",)),
        "line18": ("sum", ("line16", "line17")),
        "line21": ("sum", ("line19", "line20")),
        "line22": ("subtract_floor_zero", ("line18", "line21")),
        "line24": ("sum", ("line22", "line23")),
    }
    for output, (_, dependencies) in operations.items():
        for dependency in dependencies:
            graph.add_edge(TaxEdge(
                f"{dependency}-to-{output}",
                dependency,
                output,
                "CALCULATED_FROM",
                2025,
                (SOURCE_ID,),
                verification_status=VerificationStatus.REVIEWED,
            ))

    tax_table_row = TaxTableRow(
        row_id="irs-2025-single-42750-42800",
        tax_year=2025,
        filing_status="single",
        lower_bound=Decimal("42750"),
        upper_bound=Decimal("42800"),
        tax=Decimal("4895"),
        source_id=SOURCE_ID,
    )
    expected_outputs = {
        "line9": Decimal("60500"),
        "line11a": Decimal("60500"),
        "line14": Decimal("17750"),
        "line15": Decimal("42750"),
        "line16": Decimal("4895"),
        "line18": Decimal("4895"),
        "line21": Decimal("0"),
        "line22": Decimal("4895"),
        "line24": Decimal("4895"),
    }
    for index, (output, (operation, dependencies)) in enumerate(operations.items()):
        spec = CalculationSpec(
            calculation_id=f"calc:{output}",
            tax_year=2025,
            operation=operation,
            input_concepts=dependencies,
            output_concept=output,
            filing_status="single" if operation == "tax_table_lookup" else None,
            tax_table_rows=(tax_table_row,) if operation == "tax_table_lookup" else (),
        )
        rule = CalculationRuleRecord(
            rule_id=f"rule:{output}",
            version="2025.1",
            output_node_id=output,
            spec=spec,
            source_ids=(SOURCE_ID,),
            authority_uris=(AUTHORITY_URI,),
            registered_at=now,
        )
        rule_repository.register(rule)
        rule_repository.record_review(CalculationRuleReviewEvent(
            event_id=f"approve:{output}",
            rule_id=rule.rule_id,
            version=rule.version,
            decision=RuleDecision.APPROVED,
            reviewer="synthetic-tax-domain-reviewer",
            rationale=f"Test fixture approval for {output}.",
            recorded_at=now.replace(minute=10 + index),
        ))

    try:
        result = PersistedGraphExecutionService(rule_repository).execute(
            graph, "line24", 2025, facts
        )
        assert result.status is RuntimeStatus.COMPLETE
        assert result.value == Decimal("4895")
        assert result.output_fact is not None
        assert result.output_fact.concept_id == "line24"
        assert set(result.output_fact.evidence_ids) == {
            evidence_id for _, evidence_id in fact_values.values()
        }
        actual_outputs = {step.node_id: step.output_value for step in result.trace}
        assert actual_outputs == expected_outputs
        assert result.trace[4].lookup_row_id == "irs-2025-single-42750-42800"
        assert all(step.rule_version == "2025.1" for step in result.trace)
        assert all(step.source_ids == (SOURCE_ID,) for step in result.trace)
    finally:
        engine.dispose()
