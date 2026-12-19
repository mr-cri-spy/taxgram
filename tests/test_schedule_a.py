from taxgram.schedule_a import SCHEDULEA_2025, SCHEDULEA_SOURCE_ID


def test_2025_schedule_a_catalog_has_unique_source_backed_fields() -> None:
    assert SCHEDULEA_2025.validate() == []
    assert len(SCHEDULEA_2025.fields) == 29
    assert all(field.tax_year == 2025 for field in SCHEDULEA_2025.fields)
    assert all(field.source_id == SCHEDULEA_SOURCE_ID for field in SCHEDULEA_2025.fields)


def test_schedule_a_medical_salt_interest_charity_and_total_dependencies() -> None:
    assert set(SCHEDULEA_2025.field("3").dependencies) == {"2"}
    assert set(SCHEDULEA_2025.field("4").dependencies) == {"1", "3"}
    assert set(SCHEDULEA_2025.field("5d").dependencies) == {"5a", "5b", "5c"}
    assert set(SCHEDULEA_2025.field("7").dependencies) == {"5e", "6.amount"}
    assert set(SCHEDULEA_2025.field("8e").dependencies) == {"8a", "8b", "8c"}
    assert set(SCHEDULEA_2025.field("10").dependencies) == {"8e", "9"}
    assert set(SCHEDULEA_2025.field("14").dependencies) == {"11", "12", "13"}
    assert set(SCHEDULEA_2025.field("17").dependencies) == {"4", "7", "10", "14", "15", "16.amount"}


def test_schedule_a_elections_and_descriptions_are_typed() -> None:
    assert SCHEDULEA_2025.field("5a.sales_tax_election").data_type.value == "boolean"
    assert SCHEDULEA_2025.field("8.home_loan_other_use").data_type.value == "boolean"
    assert SCHEDULEA_2025.field("18").data_type.value == "boolean"
    assert SCHEDULEA_2025.field("6.description").data_type.value == "text"
