from taxgram.schedule_8812 import SCHEDULE8812_2025, SCHEDULE8812_SOURCE_ID


def test_2025_schedule8812_catalog_has_unique_source_backed_fields() -> None:
    assert SCHEDULE8812_2025.validate() == []
    assert len(SCHEDULE8812_2025.fields) == 33
    assert all(field.tax_year == 2025 for field in SCHEDULE8812_2025.fields)
    assert all(field.source_id == SCHEDULE8812_SOURCE_ID for field in SCHEDULE8812_2025.fields)


def test_schedule8812_child_tax_credit_and_additional_credit_subtotals() -> None:
    assert set(SCHEDULE8812_2025.field("3").dependencies) == {"1", "2a", "2b", "2c", "2d"}
    assert set(SCHEDULE8812_2025.field("8").dependencies) == {"5", "7"}
    assert set(SCHEDULE8812_2025.field("12.amount").dependencies) == {"8", "11"}
    assert set(SCHEDULE8812_2025.field("14").dependencies) == {"12.amount", "13"}
    assert set(SCHEDULE8812_2025.field("17").dependencies) == {"16a", "16b"}
    assert set(SCHEDULE8812_2025.field("20").dependencies) == {"19"}
    assert set(SCHEDULE8812_2025.field("23").dependencies) == {"21", "22"}
    assert set(SCHEDULE8812_2025.field("27").dependencies) == {"17", "26"}


def test_schedule8812_eligibility_and_count_fields_are_typed() -> None:
    assert SCHEDULE8812_2025.field("4").data_type.value == "number"
    assert SCHEDULE8812_2025.field("6").data_type.value == "number"
    assert SCHEDULE8812_2025.field("12.eligible").data_type.value == "boolean"
    assert SCHEDULE8812_2025.field("15").data_type.value == "text"
