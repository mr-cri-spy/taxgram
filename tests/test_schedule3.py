from taxgram.schedule3 import SCHEDULE3_2025, SCHEDULE3_SOURCE_ID


def test_2025_schedule3_catalog_has_unique_source_backed_fields() -> None:
    assert SCHEDULE3_2025.validate() == []
    assert len(SCHEDULE3_2025.fields) == 35
    assert all(field.tax_year == 2025 for field in SCHEDULE3_2025.fields)
    assert all(field.source_id == SCHEDULE3_SOURCE_ID for field in SCHEDULE3_2025.fields)


def test_schedule3_credit_and_refundable_payment_subtotals() -> None:
    assert set(SCHEDULE3_2025.field("7").dependencies) == {
        "6a", "6b", "6c", "6d", "6f", "6g", "6h", "6i", "6j", "6k", "6l", "6m", "6z.amount"
    }
    assert set(SCHEDULE3_2025.field("8").dependencies) == {"1", "2", "3", "4", "5a", "5b", "7"}
    assert set(SCHEDULE3_2025.field("14").dependencies) == {"13a", "13b", "13c", "13d", "13z.amount"}
    assert set(SCHEDULE3_2025.field("15").dependencies) == {"9", "10", "11", "12", "14"}


def test_schedule3_reserved_and_other_credit_fields_are_typed() -> None:
    assert SCHEDULE3_2025.field("6e").data_type.value == "text"
    assert SCHEDULE3_2025.field("6z.description").data_type.value == "text"
    assert SCHEDULE3_2025.field("13z.description").data_type.value == "text"
