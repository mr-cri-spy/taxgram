from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import create_engine

from taxgram.calculations import CalculationSpec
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


def _approved_service():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    create_schema(engine)
    source_repo = SQLAlchemySourceRepository(engine)
    rule_repo = SQLAlchemyCalculationRuleRepository(engine)
    now = datetime(2026, 12, 20, 10, 0, tzinfo=UTC)
    source_id = "irs:form1040-instructions:2025:v1"
    source = SourceRecord(
        source_id=source_id,
        title="Instructions for Form 1040 (2025)",
        uri="https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",
        category="instructions",
        tax_years=(2025,),
        retrieved_at=now,
        content_sha256="a" * 64,
    )
    source_repo.register(source)
    for index, status in enumerate((
        VerificationStatus.EXTRACTED,
        VerificationStatus.SOURCE_VERIFIED,
        VerificationStatus.REVIEWED,
    )):
        source_repo.record_review(SourceReviewEvent(
            event_id=f"source-review-{index}",
            source_id=source_id,
            status=status,
            reviewer="tax-domain-reviewer",
            rationale=f"Reviewed source state: {status.value}",
            recorded_at=now.replace(minute=now.minute + index + 1),
        ))

    rule = CalculationRuleRecord(
        rule_id="rule:income-total",
        version="2025.1",
        output_node_id="income",
        spec=CalculationSpec(
            "calc:income-total", 2025, "sum", ("wages", "interest"), "income"
        ),
        source_ids=(source_id,),
        authority_uris=("https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",),
        registered_at=now,
    )
    rule_repo.register(rule)
    rule_repo.record_review(CalculationRuleReviewEvent(
        event_id="approve-income-rule",
        rule_id=rule.rule_id,
        version=rule.version,
        decision=RuleDecision.APPROVED,
        reviewer="tax-domain-reviewer",
        rationale="Reviewed against the cited 2025 IRS instructions.",
        recorded_at=now.replace(minute=10),
    ))
    return engine, rule_repo


def _graph() -> TaxKnowledgeGraph:
    graph = TaxKnowledgeGraph()
    source_id = "irs:form1040-instructions:2025:v1"
    graph.add_node(TaxNode(
        source_id, "IRS_Source", "2025 Form 1040 Instructions", 2025,
        (source_id,), {"catalog_status": "reviewed"},
    ))
    for node_id in ("wages", "interest", "income"):
        graph.add_node(TaxNode(
            node_id, "FormField", node_id, 2025, (source_id,),
            {"catalog_status": "reviewed"},
        ))
        graph.add_edge(TaxEdge(
            f"defines:{node_id}", source_id, node_id, "DEFINES_FIELD", 2025,
            (source_id,), verification_status=VerificationStatus.REVIEWED,
        ))
    for dependency in ("wages", "interest"):
        graph.add_edge(TaxEdge(
            f"{dependency}-to-income", dependency, "income", "CALCULATED_FROM", 2025,
            (source_id,), verification_status=VerificationStatus.REVIEWED,
        ))
    return graph


def _facts() -> dict[str, FactValue]:
    return {
        "wages": FactValue(
            "fact:wages", "wages", Decimal("60000"), 2025,
            FactStatus.VERIFIED, ("evidence:w2:page1",),
        ),
        "interest": FactValue(
            "fact:interest", "interest", Decimal("500"), 2025,
            FactStatus.VERIFIED, ("evidence:1099int:page1",),
        ),
    }


def test_persisted_approved_rule_is_loaded_and_executed_with_lineage() -> None:
    engine, rule_repo = _approved_service()
    try:
        result = PersistedGraphExecutionService(rule_repo).execute(
            _graph(), "income", 2025, _facts()
        )
        assert result.status is RuntimeStatus.COMPLETE
        assert result.value == Decimal("60500")
        assert result.output_fact is not None
        assert set(result.output_fact.evidence_ids) == {
            "evidence:w2:page1", "evidence:1099int:page1"
        }
        assert result.trace[0].rule_id == "rule:income-total"
        assert result.trace[0].rule_version == "2025.1"
        assert result.trace[0].source_ids == ("irs:form1040-instructions:2025:v1",)
    finally:
        engine.dispose()


def test_persisted_execution_blocks_when_no_approved_rule_exists() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    create_schema(engine)
    try:
        repository = SQLAlchemyCalculationRuleRepository(engine)
        result = PersistedGraphExecutionService(repository).execute(
            _graph(), "income", 2025, _facts()
        )
        assert result.status is RuntimeStatus.BLOCKED
        assert any(blocker.code == "missing_calculation_rule" for blocker in result.blockers)
    finally:
        engine.dispose()
