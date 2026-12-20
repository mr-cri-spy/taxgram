from taxgram.schedule1 import SCHEDULE1_2025, SCHEDULE1_SOURCE_ID


def test_2025_schedule1_catalog_has_unique_source_backed_fields() -> None:
    assert SCHEDULE1_2025.validate() == []
    assert len(SCHEDULE1_2025.fields) == 73
    assert all(field.tax_year == 2025 for field in SCHEDULE1_2025.fields)
    assert all(field.source_id == SCHEDULE1_SOURCE_ID for field in SCHEDULE1_2025.fields)


def test_schedule1_additional_income_and_adjustments_lines_are_deterministic_dependencies() -> None:
    line_9 = SCHEDULE1_2025.field("9")
    line_10 = SCHEDULE1_2025.field("10")
    line_25 = SCHEDULE1_2025.field("25")
    line_26 = SCHEDULE1_2025.field("26")

    assert line_9.operation == "sum"
    assert "8z.amount" in line_9.dependencies
    assert line_10.operation == "sum"
    assert set(line_10.dependencies) == {"1", "2a", "3", "4", "5", "6", "7", "9"}
    assert line_25.operation == "sum"
    assert "24z.amount" in line_25.dependencies
    assert line_26.operation == "sum"
    assert set(line_26.dependencies) == {"11", "12", "13", "14", "15", "16", "17", "18", "19a", "20", "21", "22", "23", "25"}


def test_schedule1_non_calculation_fields_have_typed_provenance() -> None:
    assert SCHEDULE1_2025.field("2b").data_type.value == "date"
    assert SCHEDULE1_2025.field("19b").data_type.value == "ssn"
    assert SCHEDULE1_2025.field("7.repaid_checkbox").data_type.value == "boolean"
    assert SCHEDULE1_2025.field("24z.description").data_type.value == "text"


def test_schedule1_taxpayer_identity_header_fields_are_typed() -> None:
    assert SCHEDULE1_2025.field("header.name").data_type.value == "text"
    assert SCHEDULE1_2025.field("header.ssn").data_type.value == "ssn"
