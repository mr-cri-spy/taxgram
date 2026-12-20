from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import create_engine

from taxgram.calculations import CalculationSpec
from taxgram.models import SourceRecord, VerificationStatus
from taxgram.persistence import SQLAlchemySourceRepository, create_schema
from taxgram.rule_registry import (
    CalculationRuleRecord,
    CalculationRuleReviewEvent,
    RuleDecision,
    SQLAlchemyCalculationRuleRepository,
)
from taxgram.sources import SourceReviewEvent


def _setup():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    create_schema(engine)
    source_repo = SQLAlchemySourceRepository(engine)
    rule_repo = SQLAlchemyCalculationRuleRepository(engine)
    now = datetime(2026, 12, 20, 10, 0, tzinfo=UTC)
    source = SourceRecord(
        source_id="irs:form1040-instructions:2025:v1",
        title="Instructions for Form 1040 (2025)",
        uri="https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",
        category="instructions",
        tax_years=(2025,),
        retrieved_at=now,
        content_sha256="a" * 64,
    )
    source_repo.register(source)
    rule = CalculationRuleRecord(
        rule_id="rule:alex-total-income",
        version="2025.1",
        output_node_id="total_income",
        spec=CalculationSpec(
            "calc:alex-total-income", 2025, "sum", ("wages", "interest"), "total_income"
        ),
        source_ids=(source.source_id,),
        authority_uris=("https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",),
        registered_at=now,
    )
    return engine, source_repo, rule_repo, source, rule, now


def _source_review(source_repo, source, start: datetime) -> None:
    events = (
        (VerificationStatus.EXTRACTED, "source-extracted"),
        (VerificationStatus.SOURCE_VERIFIED, "source-verified"),
        (VerificationStatus.REVIEWED, "source-reviewed"),
    )
    for index, (status, event_id) in enumerate(events):
        source_repo.record_review(SourceReviewEvent(
            event_id=event_id,
            source_id=source.source_id,
            status=status,
            reviewer="tax-domain-reviewer",
            rationale=f"Reviewed source state {status.value}",
            recorded_at=start.replace(minute=start.minute + index + 1),
        ))


def _review_event(rule, decision, event_id, recorded_at):
    return CalculationRuleReviewEvent(
        event_id=event_id,
        rule_id=rule.rule_id,
        version=rule.version,
        decision=decision,
        reviewer="tax-domain-reviewer",
        rationale=f"Rule decision: {decision.value}",
        recorded_at=recorded_at,
    )


def test_rule_cannot_be_approved_until_all_authority_sources_are_reviewed() -> None:
    engine, source_repo, rule_repo, source, rule, now = _setup()
    rule_repo.register(rule)

    with pytest.raises(ValueError, match="source is not reviewed"):
        rule_repo.record_review(_review_event(rule, RuleDecision.APPROVED, "approve-too-early", now))

    _source_review(source_repo, source, now)
    rule_repo.record_review(_review_event(
        rule, RuleDecision.APPROVED, "approve-rule", now.replace(minute=10)
    ))

    approved = rule_repo.get_approved(rule.rule_id, rule.version, 2025)
    assert approved is not None
    assert approved.verification_status is VerificationStatus.REVIEWED
    assert approved.spec.output_concept == "total_income"
    assert approved.source_ids == (source.source_id,)
    loaded = rule_repo.load_approved_rules(("total_income",), 2025)
    assert loaded["total_income"].rule_id == rule.rule_id
    engine.dispose()


def test_rule_is_not_executable_after_its_authority_source_is_rejected() -> None:
    engine, source_repo, rule_repo, source, rule, now = _setup()
    rule_repo.register(rule)
    _source_review(source_repo, source, now)
    rule_repo.record_review(_review_event(
        rule, RuleDecision.APPROVED, "approve-rule", now.replace(minute=10)
    ))
    assert rule_repo.get_approved(rule.rule_id, rule.version, 2025) is not None

    source_repo.record_review(SourceReviewEvent(
        event_id="source-rejected-after-rule",
        source_id=source.source_id,
        status=VerificationStatus.REJECTED,
        reviewer="tax-domain-reviewer",
        rationale="Authority version was found unsuitable.",
        recorded_at=now.replace(minute=11),
    ))

    assert rule_repo.get_approved(rule.rule_id, rule.version, 2025) is None
    engine.dispose()


def test_rule_versions_are_immutable() -> None:
    engine, _, rule_repo, _, rule, now = _setup()
    rule_repo.register(rule)
    rule_repo.register(rule)

    changed = CalculationRuleRecord(
        rule_id=rule.rule_id,
        version=rule.version,
        output_node_id=rule.output_node_id,
        spec=CalculationSpec(
            "calc:alex-total-income", 2025, "sum", ("wages",), "total_income"
        ),
        source_ids=rule.source_ids,
        authority_uris=rule.authority_uris,
        registered_at=now,
    )
    with pytest.raises(ValueError, match="immutable"):
        rule_repo.register(changed)
    engine.dispose()


def test_rule_review_transitions_are_append_only_and_fail_closed() -> None:
    engine, _, rule_repo, _, rule, now = _setup()
    rule_repo.register(rule)
    rule_repo.record_review(_review_event(
        rule, RuleDecision.REJECTED, "reject-rule", now.replace(minute=1)
    ))

    with pytest.raises(ValueError, match="invalid calculation rule transition"):
        rule_repo.record_review(_review_event(
            rule, RuleDecision.APPROVED, "approve-rejected-rule", now.replace(minute=2)
        ))
    assert rule_repo.current_decision(rule.rule_id, rule.version) is RuleDecision.REJECTED
    assert rule_repo.get_approved(rule.rule_id, rule.version, 2025) is None
    engine.dispose()


def test_rule_cannot_be_loaded_for_another_tax_year() -> None:
    engine, source_repo, rule_repo, source, rule, now = _setup()
    rule_repo.register(rule)
    _source_review(source_repo, source, now)
    rule_repo.record_review(_review_event(
        rule, RuleDecision.APPROVED, "approve-rule", now.replace(minute=10)
    ))

    assert rule_repo.get_approved(rule.rule_id, rule.version, 2024) is None
    engine.dispose()


def test_rule_approval_requires_tax_year_applicable_source() -> None:
    engine, source_repo, rule_repo, source, rule, now = _setup()
    wrong_year_rule = CalculationRuleRecord(
        rule_id="rule:wrong-year",
        version="2024.1",
        output_node_id="total_income",
        spec=CalculationSpec(
            "calc:wrong-year", 2024, "sum", ("wages", "interest"), "total_income"
        ),
        source_ids=(source.source_id,),
        authority_uris=rule.authority_uris,
        registered_at=now,
    )
    rule_repo.register(wrong_year_rule)
    _source_review(source_repo, source, now)

    with pytest.raises(ValueError, match="not applicable to tax year"):
        rule_repo.record_review(_review_event(
            wrong_year_rule, RuleDecision.APPROVED, "approve-wrong-year", now.replace(minute=10)
        ))
    engine.dispose()


def test_tax_table_rows_round_trip_through_persisted_rule_spec() -> None:
    from taxgram.calculations import TaxTableRow

    engine, source_repo, rule_repo, source, _, now = _setup()
    row = TaxTableRow(
        "irs-2025-single-42750-42800", 2025, "single",
        Decimal("42750"), Decimal("42800"), Decimal("4895"), source.source_id,
    )
    rule = CalculationRuleRecord(
        rule_id="rule:alex-line16",
        version="2025.1",
        output_node_id="income_tax",
        spec=CalculationSpec(
            "calc:alex-line16", 2025, "tax_table_lookup", ("taxable_income",),
            "income_tax", filing_status="single", tax_table_rows=(row,),
        ),
        source_ids=(source.source_id,),
        authority_uris=("https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",),
        registered_at=now,
    )
    rule_repo.register(rule)
    _source_review(source_repo, source, now)
    rule_repo.record_review(_review_event(
        rule, RuleDecision.APPROVED, "approve-line16-rule", now.replace(minute=10)
    ))

    approved = rule_repo.get_approved(rule.rule_id, rule.version, 2025)
    assert approved is not None
    restored = approved.spec.tax_table_rows[0]
    assert restored.row_id == row.row_id
    assert restored.lower_bound == Decimal("42750")
    assert restored.upper_bound == Decimal("42800")
    assert restored.tax == Decimal("4895")
    engine.dispose()
