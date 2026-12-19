from taxgram.schedule_b import SCHEDULEB_2025, SCHEDULEB_SOURCE_ID


def test_2025_schedule_b_catalog_has_unique_source_backed_fields() -> None:
    assert SCHEDULEB_2025.validate() == []
    assert len(SCHEDULEB_2025.fields) == 12
    assert all(field.tax_year == 2025 for field in SCHEDULEB_2025.fields)
    assert all(field.source_id == SCHEDULEB_SOURCE_ID for field in SCHEDULEB_2025.fields)


def test_schedule_b_interest_and_dividend_totals_are_deterministic_dependencies() -> None:
    assert set(SCHEDULEB_2025.field("2").dependencies) == {"1.payer_amount"}
    assert set(SCHEDULEB_2025.field("4").dependencies) == {"2", "3"}
    assert set(SCHEDULEB_2025.field("6").dependencies) == {"5.payer_amount"}


def test_schedule_b_foreign_account_and_trust_questions_are_typed() -> None:
    assert SCHEDULEB_2025.field("7a.foreign_account").data_type.value == "boolean"
    assert SCHEDULEB_2025.field("7a.fbar_required").data_type.value == "boolean"
    assert SCHEDULEB_2025.field("7b.countries").data_type.value == "text"
    assert SCHEDULEB_2025.field("8.foreign_trust").data_type.value == "boolean"
