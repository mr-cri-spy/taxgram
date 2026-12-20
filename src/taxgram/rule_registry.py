"""Versioned calculation-rule registry with append-only human approval events."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any
from urllib.parse import urlparse

from sqlalchemy import insert, select
from sqlalchemy.engine import Engine

from .calculations import CalculationSpec, TaxTableRow
from .models import VerificationStatus
from .persistence import (
    calculation_rule_review_events,
    calculation_rules,
    source_records,
    source_review_events,
)
from .runtime import ReviewedCalculationRule


class RuleDecision(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    REVOKED = "revoked"


_ALLOWED_RULE_TRANSITIONS: dict[RuleDecision, frozenset[RuleDecision]] = {
    RuleDecision.PENDING: frozenset({RuleDecision.APPROVED, RuleDecision.REJECTED}),
    RuleDecision.APPROVED: frozenset({RuleDecision.REVOKED}),
    RuleDecision.REJECTED: frozenset(),
    RuleDecision.REVOKED: frozenset(),
}


@dataclass(frozen=True, slots=True)
class CalculationRuleRecord:
    rule_id: str
    version: str
    output_node_id: str
    spec: CalculationSpec
    source_ids: tuple[str, ...]
    authority_uris: tuple[str, ...]
    registered_at: datetime
    valid_from: date | None = None
    valid_to: date | None = None

    def __post_init__(self) -> None:
        if any(not value.strip() for value in (
            self.rule_id, self.version, self.output_node_id,
        )):
            raise ValueError("rule identity and output node must not be blank")
        if self.spec.output_concept != self.output_node_id:
            raise ValueError("rule output node must match the calculation specification")
        if self.spec.tax_year < 1900 or self.spec.tax_year > 2200:
            raise ValueError("invalid calculation rule tax year")
        if (
            not self.source_ids
            or len(set(self.source_ids)) != len(self.source_ids)
            or any(not source_id.strip() for source_id in self.source_ids)
        ):
            raise ValueError("rule source IDs must be non-empty and unique")
        if not self.authority_uris or any(
            urlparse(uri).scheme != "https" or not urlparse(uri).netloc
            for uri in self.authority_uris
        ):
            raise ValueError("rule authority references must be absolute HTTPS URLs")
        if len(set(self.spec.input_concepts)) != len(self.spec.input_concepts):
            raise ValueError("calculation rule inputs must be unique")
        table_sources = {row.source_id for row in self.spec.tax_table_rows}
        if not table_sources.issubset(set(self.source_ids)):
            raise ValueError("every tax-table row source must be cited by the rule")
        if self.valid_from and self.valid_to and self.valid_to < self.valid_from:
            raise ValueError("valid_to cannot precede valid_from")
        if self.registered_at.tzinfo is None or self.registered_at.utcoffset() is None:
            raise ValueError("registered_at must be timezone-aware")


@dataclass(frozen=True, slots=True)
class CalculationRuleReviewEvent:
    event_id: str
    rule_id: str
    version: str
    decision: RuleDecision
    reviewer: str
    rationale: str
    recorded_at: datetime

    def __post_init__(self) -> None:
        if any(not value.strip() for value in (
            self.event_id, self.rule_id, self.version, self.reviewer, self.rationale,
        )):
            raise ValueError("review event identity, reviewer and rationale must not be blank")
        if self.decision is RuleDecision.PENDING:
            raise ValueError("pending is an implicit state, not a review event")
        if self.recorded_at.tzinfo is None or self.recorded_at.utcoffset() is None:
            raise ValueError("review event timestamp must be timezone-aware")


class SQLAlchemyCalculationRuleRepository:
    """Immutable rule versions plus append-only approval/rejection/revocation events."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def register(self, rule: CalculationRuleRecord) -> None:
        values = self._rule_values(rule)
        with self.engine.begin() as connection:
            existing = connection.execute(
                select(calculation_rules)
                .where(
                    calculation_rules.c.rule_id == rule.rule_id,
                    calculation_rules.c.version == rule.version,
                )
                .with_for_update()
            ).mappings().one_or_none()
            if existing is None:
                connection.execute(insert(calculation_rules).values(**values))
                return
            if any(
                existing[key] != value
                for key, value in values.items()
                if key != "registered_at"
            ):
                raise ValueError("calculation rule versions are immutable; register a new version")

    def record_review(self, event: CalculationRuleReviewEvent) -> None:
        with self.engine.begin() as connection:
            rule = connection.execute(
                select(calculation_rules)
                .where(
                    calculation_rules.c.rule_id == event.rule_id,
                    calculation_rules.c.version == event.version,
                )
                .with_for_update()
            ).mappings().one_or_none()
            if rule is None:
                raise KeyError(f"unknown calculation rule: {event.rule_id}@{event.version}")

            latest = connection.execute(
                select(
                    calculation_rule_review_events.c.decision,
                    calculation_rule_review_events.c.recorded_at,
                )
                .where(
                    calculation_rule_review_events.c.rule_id == event.rule_id,
                    calculation_rule_review_events.c.version == event.version,
                )
                .order_by(calculation_rule_review_events.c.sequence.desc())
                .limit(1)
            ).one_or_none()
            current = RuleDecision(latest.decision) if latest else RuleDecision.PENDING
            if event.decision not in _ALLOWED_RULE_TRANSITIONS[current]:
                raise ValueError(
                    f"invalid calculation rule transition: {current.value} -> {event.decision.value}"
                )
            if event.decision is RuleDecision.APPROVED:
                self._require_approved_sources(connection, rule)
            if latest:
                prior_time = latest.recorded_at
                if prior_time.tzinfo is None:
                    prior_time = prior_time.replace(tzinfo=event.recorded_at.tzinfo)
                if event.recorded_at < prior_time:
                    raise ValueError("calculation rule review timestamps must be non-decreasing")

            connection.execute(insert(calculation_rule_review_events).values(
                event_id=event.event_id,
                rule_id=event.rule_id,
                version=event.version,
                decision=event.decision.value,
                reviewer=event.reviewer,
                rationale=event.rationale,
                recorded_at=event.recorded_at,
            ))

    def current_decision(self, rule_id: str, version: str) -> RuleDecision:
        with self.engine.connect() as connection:
            exists = connection.execute(
                select(calculation_rules.c.rule_id).where(
                    calculation_rules.c.rule_id == rule_id,
                    calculation_rules.c.version == version,
                )
            ).scalar_one_or_none()
            if exists is None:
                raise KeyError(f"unknown calculation rule: {rule_id}@{version}")
            decision = connection.execute(
                select(calculation_rule_review_events.c.decision)
                .where(
                    calculation_rule_review_events.c.rule_id == rule_id,
                    calculation_rule_review_events.c.version == version,
                )
                .order_by(calculation_rule_review_events.c.sequence.desc())
                .limit(1)
            ).scalar_one_or_none()
        return RuleDecision(decision) if decision else RuleDecision.PENDING

    def get_approved(
        self, rule_id: str, version: str, tax_year: int
    ) -> ReviewedCalculationRule | None:
        with self.engine.begin() as connection:
            row = connection.execute(
                select(calculation_rules).where(
                    calculation_rules.c.rule_id == rule_id,
                    calculation_rules.c.version == version,
                    calculation_rules.c.tax_year == tax_year,
                )
                .with_for_update()
            ).mappings().one_or_none()
            if row is None:
                return None
            decision = connection.execute(
                select(calculation_rule_review_events.c.decision)
                .where(
                    calculation_rule_review_events.c.rule_id == rule_id,
                    calculation_rule_review_events.c.version == version,
                )
                .order_by(calculation_rule_review_events.c.sequence.desc())
                .limit(1)
            ).scalar_one_or_none()
            if decision != RuleDecision.APPROVED.value:
                return None
            try:
                self._require_approved_sources(connection, row)
            except ValueError:
                return None

        spec = self._spec_from_json(row["spec_json"])
        return ReviewedCalculationRule(
            rule_id=row["rule_id"],
            version=row["version"],
            spec=spec,
            source_ids=tuple(row["source_ids"]),
            authority_uris=tuple(row["authority_uris"]),
            verification_status=VerificationStatus.REVIEWED,
            valid_from=row["valid_from"],
            valid_to=row["valid_to"],
        )

    def load_approved_rules(
        self, output_node_ids: tuple[str, ...], tax_year: int
    ) -> dict[str, ReviewedCalculationRule]:
        """Load the unique approved rule for each requested graph output node."""
        if not output_node_ids:
            return {}
        with self.engine.connect() as connection:
            rows = connection.execute(
                select(
                    calculation_rules.c.rule_id,
                    calculation_rules.c.version,
                    calculation_rules.c.output_node_id,
                ).where(
                    calculation_rules.c.output_node_id.in_(output_node_ids),
                    calculation_rules.c.tax_year == tax_year,
                )
            ).mappings().all()

        approved: dict[str, ReviewedCalculationRule] = {}
        for row in rows:
            rule = self.get_approved(row["rule_id"], row["version"], tax_year)
            if rule is None:
                continue
            output_node_id = row["output_node_id"]
            if output_node_id in approved:
                raise ValueError(
                    f"multiple approved rule versions target graph node {output_node_id}; "
                    "reconcile versions before execution"
                )
            approved[output_node_id] = rule
        return approved

    @staticmethod
    def _require_approved_sources(connection: Any, rule: Any) -> None:
        for source_id in rule["source_ids"]:
            source = connection.execute(
                select(source_records)
                .where(source_records.c.source_id == source_id)
                .with_for_update()
            ).mappings().one_or_none()
            if source is None:
                raise ValueError(f"calculation rule source is not registered: {source_id}")
            if rule["tax_year"] not in source["tax_years"]:
                raise ValueError(
                    f"calculation rule source is not applicable to tax year {rule['tax_year']}: {source_id}"
                )
            latest = connection.execute(
                select(source_review_events.c.status)
                .where(source_review_events.c.source_id == source_id)
                .order_by(source_review_events.c.sequence.desc())
                .limit(1)
            ).scalar_one_or_none()
            status = VerificationStatus(latest or source["verification_status"])
            if status is not VerificationStatus.REVIEWED:
                raise ValueError(f"calculation rule source is not reviewed: {source_id}")

    @staticmethod
    def _rule_values(rule: CalculationRuleRecord) -> dict[str, Any]:
        return {
            "rule_id": rule.rule_id,
            "version": rule.version,
            "output_node_id": rule.output_node_id,
            "tax_year": rule.spec.tax_year,
            "spec_json": SQLAlchemyCalculationRuleRepository._spec_to_json(rule.spec),
            "source_ids": list(rule.source_ids),
            "authority_uris": list(rule.authority_uris),
            "valid_from": rule.valid_from,
            "valid_to": rule.valid_to,
            "registered_at": rule.registered_at,
        }

    @staticmethod
    def _spec_to_json(spec: CalculationSpec) -> dict[str, Any]:
        return {
            "calculation_id": spec.calculation_id,
            "tax_year": spec.tax_year,
            "operation": spec.operation,
            "input_concepts": list(spec.input_concepts),
            "output_concept": spec.output_concept,
            "rounding_places": spec.rounding_places,
            "filing_status": spec.filing_status,
            "tax_table_rows": [
                {
                    "row_id": row.row_id,
                    "tax_year": row.tax_year,
                    "filing_status": row.filing_status,
                    "lower_bound": str(row.lower_bound),
                    "upper_bound": str(row.upper_bound),
                    "tax": str(row.tax),
                    "source_id": row.source_id,
                }
                for row in spec.tax_table_rows
            ],
        }

    @staticmethod
    def _spec_from_json(value: dict[str, Any]) -> CalculationSpec:
        rows = tuple(
            TaxTableRow(
                row_id=row["row_id"],
                tax_year=int(row["tax_year"]),
                filing_status=row["filing_status"],
                lower_bound=Decimal(row["lower_bound"]),
                upper_bound=Decimal(row["upper_bound"]),
                tax=Decimal(row["tax"]),
                source_id=row["source_id"],
            )
            for row in value.get("tax_table_rows", [])
        )
        return CalculationSpec(
            calculation_id=value["calculation_id"],
            tax_year=int(value["tax_year"]),
            operation=value["operation"],
            input_concepts=tuple(value["input_concepts"]),
            output_concept=value["output_concept"],
            rounding_places=int(value.get("rounding_places", 0)),
            filing_status=value.get("filing_status"),
            tax_table_rows=rows,
        )
