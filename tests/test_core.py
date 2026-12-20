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
    graph.add_edge(TaxEdge("e1", "concept:wages", "field:1040:1a", "POPULATES_FIELD", 2025, ("irs:1040-2025",), verification_status=VerificationStatus.REVIEWED))
    graph.add_edge(TaxEdge("e2", "concept:wages", "field:1040:1z", "POPULATES_FIELD", 2024, ("irs:1040-2024",), verification_status=VerificationStatus.REVIEWED))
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


def test_2025_source_catalog_is_candidate_not_verified() -> None:
    from taxgram.source_catalog import candidate_irs_sources_2025

    sources = candidate_irs_sources_2025()
    assert {source.category for source in sources} == {"form", "instructions", "schedule"}
    assert len(sources) == 14
    assert all(source.uri.startswith("https://www.irs.gov/pub/irs-prior/") for source in sources)
    assert all(source.tax_years == (2025,) for source in sources)
    assert all(source.content_sha256 is None for source in sources)
    assert all(source.verification_status is VerificationStatus.DISCOVERED for source in sources)


def test_pdf_store_is_content_addressed_and_rejects_untrusted_source(tmp_path) -> None:
    from taxgram.source_catalog import candidate_irs_sources_2025
    from taxgram.source_store import FilesystemSourceDocumentStore

    source = candidate_irs_sources_2025()[0]
    store = FilesystemSourceDocumentStore(tmp_path)
    artifact = store.store_pdf(source, b"%PDF-1.7\nsynthetic test bytes")
    assert artifact.size_bytes == len(b"%PDF-1.7\nsynthetic test bytes")
    assert (tmp_path / artifact.storage_key).read_bytes() == b"%PDF-1.7\nsynthetic test bytes"
    assert store.store_pdf(source, b"%PDF-1.7\nsynthetic test bytes").sha256 == artifact.sha256
    untrusted = SourceRecord("third-party", "Third-party PDF", "https://example.com/file.pdf", "other")
    with pytest.raises(ValueError, match="official authority allowlist"):
        store.store_pdf(untrusted, b"%PDF-1.7\nbytes")


def test_pdf_store_rejects_bad_pdf_and_size_limit(tmp_path) -> None:
    from taxgram.source_catalog import candidate_irs_sources_2025
    from taxgram.source_store import FilesystemSourceDocumentStore

    source = candidate_irs_sources_2025()[0]
    store = FilesystemSourceDocumentStore(tmp_path, max_bytes=10)
    with pytest.raises(ValueError, match="PDF bytes"):
        store.store_pdf(source, b"not a pdf")
    with pytest.raises(ValueError, match="size limit"):
        store.store_pdf(source, b"%PDF-1.7\nthis is too long")


def test_official_source_fetcher_retrieves_pdf_with_mock_transport(tmp_path) -> None:
    import httpx
    from taxgram.source_catalog import candidate_irs_sources_2025
    from taxgram.source_fetch import OfficialSourceFetcher
    from taxgram.source_store import FilesystemSourceDocumentStore

    payload = b"%PDF-1.7\nmock official IRS document"
    transport = httpx.MockTransport(lambda request: httpx.Response(200, headers={"content-type": "application/pdf"}, content=payload))
    source = candidate_irs_sources_2025()[0]
    artifact = OfficialSourceFetcher(FilesystemSourceDocumentStore(tmp_path), transport=transport).fetch(source)
    assert artifact.sha256
    assert (tmp_path / artifact.storage_key).read_bytes() == payload


def test_official_source_fetcher_blocks_untrusted_redirect(tmp_path) -> None:
    import httpx
    from taxgram.source_catalog import candidate_irs_sources_2025
    from taxgram.source_fetch import OfficialSourceFetcher
    from taxgram.source_store import FilesystemSourceDocumentStore

    transport = httpx.MockTransport(lambda request: httpx.Response(302, headers={"location": "https://example.com/steal"}))
    source = candidate_irs_sources_2025()[0]
    fetcher = OfficialSourceFetcher(FilesystemSourceDocumentStore(tmp_path), transport=transport)
    with pytest.raises(ValueError, match="official HTTPS allowlist"):
        fetcher.fetch(source)


def test_sqlalchemy_source_repository_persists_append_only_review_history() -> None:
    from sqlalchemy import create_engine
    from taxgram.persistence import SQLAlchemySourceRepository, create_schema

    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    create_schema(engine)
    repository = SQLAlchemySourceRepository(engine)
    source = SourceRecord(
        "irs:form1040:2025:db", "Form 1040 (2025)", "https://www.irs.gov/pub/irs-prior/f1040--2025.pdf",
        "form", (2025,), retrieved_at=datetime(2026, 12, 19, tzinfo=UTC), content_sha256="b" * 64,
    )
    repository.register(source)
    assert repository.current_status(source.source_id) is VerificationStatus.DISCOVERED
    for event_id, status in (("z-event", VerificationStatus.EXTRACTED), ("a-event", VerificationStatus.SOURCE_VERIFIED), ("m-event", VerificationStatus.REVIEWED)):
        repository.record_review(SourceReviewEvent(event_id, source.source_id, status, "reviewer", "verified metadata", datetime(2026, 12, 19, tzinfo=UTC)))
    assert repository.current_status(source.source_id) is VerificationStatus.REVIEWED
    assert repository.is_usable(source.source_id, 2025)
    assert not repository.is_usable(source.source_id, 2024)


def test_sqlalchemy_repository_persists_retrieval_hash_without_auto_approval() -> None:
    from sqlalchemy import create_engine
    from taxgram.persistence import SQLAlchemySourceRepository, create_schema
    from taxgram.source_catalog import candidate_irs_sources_2025

    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    create_schema(engine)
    repository = SQLAlchemySourceRepository(engine)
    source = candidate_irs_sources_2025()[0]
    repository.ensure_registered(source)
    repository.ensure_registered(source)
    retrieved_at = datetime(2026, 12, 19, tzinfo=UTC)
    repository.record_retrieval(source.source_id, retrieved_at, "d" * 64)
    assert repository.current_status(source.source_id) is VerificationStatus.DISCOVERED
    assert repository.is_usable(source.source_id, 2025) is False
    with pytest.raises(ValueError, match="new source version"):
        repository.record_retrieval(source.source_id, retrieved_at, "e" * 64)
    engine.dispose()


def test_tax_table_lookup_uses_tax_year_filing_status_and_interval() -> None:
    from taxgram.calculations import (
        CalculationSpec,
        CalculationStatus,
        DeterministicCalculationEngine,
        TaxTableRow,
    )

    row = TaxTableRow(
        "irs-2025-single-42750-42800", 2025, "single",
        Decimal("42750"), Decimal("42800"), Decimal("4895"),
        "irs:form1040-instructions:2025:v1",
    )
    spec = CalculationSpec(
        "calc:2025-line16", 2025, "tax_table_lookup", ("taxable_income",),
        "form1040:2025:line16", filing_status="single", tax_table_rows=(row,),
    )
    fact = FactValue("fact:taxable-income", "taxable_income", Decimal("42750"),
                     2025, FactStatus.VERIFIED, ("evidence:alex",))

    result = DeterministicCalculationEngine().execute(spec, {"taxable_income": fact})

    assert result.status is CalculationStatus.COMPLETE
    assert result.value == Decimal("4895")
    assert result.lookup_row_id == "irs-2025-single-42750-42800"


def test_tax_table_lookup_blocks_wrong_filing_status_or_missing_interval() -> None:
    from taxgram.calculations import (
        CalculationSpec,
        CalculationStatus,
        DeterministicCalculationEngine,
        TaxTableRow,
    )

    row = TaxTableRow(
        "irs-2025-single-42750-42800", 2025, "single",
        Decimal("42750"), Decimal("42800"), Decimal("4895"),
        "irs:form1040-instructions:2025:v1",
    )
    spec = CalculationSpec(
        "calc:2025-line16", 2025, "tax_table_lookup", ("taxable_income",),
        "form1040:2025:line16", filing_status="married_filing_jointly",
        tax_table_rows=(row,),
    )
    fact = FactValue("fact:taxable-income", "taxable_income", Decimal("42750"),
                     2025, FactStatus.VERIFIED)

    result = DeterministicCalculationEngine().execute(spec, {"taxable_income": fact})

    assert result.status is CalculationStatus.UNSUPPORTED
    assert result.value is None
