from taxgram.schedule1a import SCHEDULE1A_2025, SCHEDULE1A_SOURCE_ID


def test_2025_schedule1a_catalog_has_unique_source_backed_fields() -> None:
    assert SCHEDULE1A_2025.validate() == []
    assert len(SCHEDULE1A_2025.fields) == 52
    assert all(field.tax_year == 2025 for field in SCHEDULE1A_2025.fields)
    assert all(field.source_id == SCHEDULE1A_SOURCE_ID for field in SCHEDULE1A_2025.fields)


def test_schedule1a_magi_and_total_deduction_arithmetic_dependencies() -> None:
    assert set(SCHEDULE1A_2025.field("2e").dependencies) == {"2a", "2b", "2c", "2d"}
    assert set(SCHEDULE1A_2025.field("3").dependencies) == {"1", "2e"}
    assert set(SCHEDULE1A_2025.field("6").dependencies) == {"4c", "5"}
    assert SCHEDULE1A_2025.field("13").operation == "phaseout_floor_zero"
    assert SCHEDULE1A_2025.field("21").operation == "phaseout_floor_zero"
    assert SCHEDULE1A_2025.field("30").operation == "phaseout_floor_zero"
    assert set(SCHEDULE1A_2025.field("37").dependencies) == {"36a", "36b"}
    assert set(SCHEDULE1A_2025.field("38").dependencies) == {"13", "21", "30", "37"}


def test_schedule1a_vehicle_vins_and_amounts_are_typed_separately() -> None:
    assert SCHEDULE1A_2025.field("22a.vin").data_type.value == "text"
    assert SCHEDULE1A_2025.field("22b.vin").data_type.value == "text"
    assert SCHEDULE1A_2025.field("22a.qualified_interest").data_type.value == "money"
    assert SCHEDULE1A_2025.field("36a").operation == "conditional_copy"
