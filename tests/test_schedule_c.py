from taxgram.schedule_c import SCHEDULEC_2025, SCHEDULEC_SOURCE_ID


def test_2025_schedule_c_catalog_has_unique_source_backed_fields() -> None:
    assert SCHEDULEC_2025.validate() == []
    assert len(SCHEDULEC_2025.fields) == 71
    assert all(field.tax_year == 2025 for field in SCHEDULEC_2025.fields)
    assert all(field.source_id == SCHEDULEC_SOURCE_ID for field in SCHEDULEC_2025.fields)


def test_schedule_c_income_expenses_cogs_and_net_profit_dependencies() -> None:
    assert set(SCHEDULEC_2025.field("3").dependencies) == {"1", "2"}
    assert set(SCHEDULEC_2025.field("5").dependencies) == {"3", "4"}
    assert set(SCHEDULEC_2025.field("7").dependencies) == {"5", "6"}
    assert len(SCHEDULEC_2025.field("28").dependencies) == 24
    assert set(SCHEDULEC_2025.field("29").dependencies) == {"7", "28"}
    assert set(SCHEDULEC_2025.field("31").dependencies) == {"29", "30"}
    assert set(SCHEDULEC_2025.field("40").dependencies) == {"35", "36", "37", "38", "39"}
    assert set(SCHEDULEC_2025.field("42").dependencies) == {"40", "41"}
    assert set(SCHEDULEC_2025.field("4").dependencies) == {"42"}


def test_schedule_c_business_metadata_and_vehicle_values_are_typed() -> None:
    assert SCHEDULEC_2025.field("A").data_type.value == "text"
    assert SCHEDULEC_2025.field("D").data_type.value == "text"
    assert SCHEDULEC_2025.field("G").data_type.value == "boolean"
    assert SCHEDULEC_2025.field("43").data_type.value == "date"
    assert SCHEDULEC_2025.field("30a").data_type.value == "number"
    assert SCHEDULEC_2025.field("44a").data_type.value == "miles"
    assert SCHEDULEC_2025.field("47b").data_type.value == "boolean"
