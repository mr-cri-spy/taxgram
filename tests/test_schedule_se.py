from taxgram.schedule_se import SCHEDULESE_2025, SCHEDULESE_SOURCE_ID


def test_2025_schedule_se_catalog_has_unique_source_backed_fields() -> None:
    assert SCHEDULESE_2025.validate() == []
    assert len(SCHEDULESE_2025.fields) == 25
    assert all(field.tax_year == 2025 for field in SCHEDULESE_2025.fields)
    assert all(field.source_id == SCHEDULESE_SOURCE_ID for field in SCHEDULESE_2025.fields)


def test_schedule_se_net_earnings_social_security_and_medicare_tax_dependencies() -> None:
    assert set(SCHEDULESE_2025.field("3").dependencies) == {"1a", "1b", "2"}
    assert set(SCHEDULESE_2025.field("4b").dependencies) == {"15", "17"}
    assert set(SCHEDULESE_2025.field("4c").dependencies) == {"4a", "4b"}
    assert set(SCHEDULESE_2025.field("6").dependencies) == {"4c", "5b"}
    assert set(SCHEDULESE_2025.field("8d").dependencies) == {"8a", "8b", "8c"}
    assert set(SCHEDULESE_2025.field("9").dependencies) == {"7", "8d"}
    assert set(SCHEDULESE_2025.field("10").dependencies) == {"6", "9"}
    assert set(SCHEDULESE_2025.field("12").dependencies) == {"10", "11"}
    assert set(SCHEDULESE_2025.field("13").dependencies) == {"12"}


def test_schedule_se_statutory_indicator_and_fixed_thresholds_are_source_backed() -> None:
    assert SCHEDULESE_2025.field("A").data_type.value == "boolean"
    assert SCHEDULESE_2025.field("7").external_references
    assert SCHEDULESE_2025.field("14").external_references
