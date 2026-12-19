"""Append-only source registry and controlled source-review transitions."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .models import SourceRecord, VerificationStatus


_ALLOWED_TRANSITIONS: dict[VerificationStatus, frozenset[VerificationStatus]] = {
    VerificationStatus.DISCOVERED: frozenset({
        VerificationStatus.EXTRACTED, VerificationStatus.UNAVAILABLE, VerificationStatus.REJECTED
    }),
    VerificationStatus.EXTRACTED: frozenset({
        VerificationStatus.SOURCE_VERIFIED, VerificationStatus.UNAVAILABLE, VerificationStatus.REJECTED
    }),
    VerificationStatus.SOURCE_VERIFIED: frozenset({VerificationStatus.REVIEWED, VerificationStatus.REJECTED}),
    VerificationStatus.REVIEWED: frozenset({VerificationStatus.REJECTED}),
    VerificationStatus.REJECTED: frozenset(),
    VerificationStatus.UNAVAILABLE: frozenset({VerificationStatus.EXTRACTED, VerificationStatus.REJECTED}),
}


@dataclass(frozen=True, slots=True)
class SourceReviewEvent:
    event_id: str
    source_id: str
    status: VerificationStatus
    reviewer: str
    rationale: str
    recorded_at: datetime

    def __post_init__(self) -> None:
        if any(not value.strip() for value in (self.event_id, self.source_id, self.reviewer, self.rationale)):
            raise ValueError("review event identifiers, reviewer and rationale must not be blank")
        if self.recorded_at.tzinfo is None or self.recorded_at.utcoffset() is None:
            raise ValueError("review event timestamp must be timezone-aware")


class SourceRegistry:
    """Append-only metadata registry; document bytes belong in a separate object store."""

    def __init__(self) -> None:
        self._sources: dict[str, SourceRecord] = {}
        self._events: list[SourceReviewEvent] = []

    @property
    def sources(self) -> tuple[SourceRecord, ...]:
        return tuple(self._sources.values())

    @property
    def events(self) -> tuple[SourceReviewEvent, ...]:
        return tuple(self._events)

    def register(self, source: SourceRecord) -> None:
        if source.source_id in self._sources:
            raise ValueError(f"source already registered: {source.source_id}")
        if source.verification_status is not VerificationStatus.DISCOVERED:
            raise ValueError("new sources must enter the registry as discovered")
        self._sources[source.source_id] = source

    def current_status(self, source_id: str) -> VerificationStatus:
        self._require_source(source_id)
        events = [event for event in self._events if event.source_id == source_id]
        return events[-1].status if events else self._sources[source_id].verification_status

    def record_review(self, event: SourceReviewEvent) -> None:
        source = self._require_source(event.source_id)
        current = self.current_status(event.source_id)
        if event.status not in _ALLOWED_TRANSITIONS[current]:
            raise ValueError(f"invalid source status transition: {current.value} -> {event.status.value}")
        if event.status is VerificationStatus.SOURCE_VERIFIED:
            if not source.content_sha256 or not source.retrieved_at:
                raise ValueError("source verification requires retrieval timestamp and content SHA-256")
        if event.status is VerificationStatus.REVIEWED and not event.rationale.strip():
            raise ValueError("review approval requires a rationale")
        if any(existing.event_id == event.event_id for existing in self._events):
            raise ValueError(f"duplicate source review event: {event.event_id}")
        prior_events = [existing for existing in self._events if existing.source_id == event.source_id]
        if prior_events and event.recorded_at < prior_events[-1].recorded_at:
            raise ValueError("source review event timestamps must be append-only and non-decreasing")
        self._events.append(event)

    def is_usable(self, source_id: str, tax_year: int) -> bool:
        source = self._require_source(source_id)
        return tax_year in source.tax_years and self.current_status(source_id) is VerificationStatus.REVIEWED

    def _require_source(self, source_id: str) -> SourceRecord:
        try:
            return self._sources[source_id]
        except KeyError as exc:
            raise KeyError(f"unknown source: {source_id}") from exc
