from taxgram.schedule2 import SCHEDULE2_2025, SCHEDULE2_SOURCE_ID


def test_2025_schedule2_catalog_has_unique_source_backed_fields() -> None:
    assert SCHEDULE2_2025.validate() == []
    assert len(SCHEDULE2_2025.fields) == 62
    assert all(field.tax_year == 2025 for field in SCHEDULE2_2025.fields)
    assert all(field.source_id == SCHEDULE2_SOURCE_ID for field in SCHEDULE2_2025.fields)


def test_schedule2_printed_tax_subtotals_are_explicit_dependencies() -> None:
    line_1z = SCHEDULE2_2025.field("1z")
    line_3 = SCHEDULE2_2025.field("3")
    line_7 = SCHEDULE2_2025.field("7")
    line_18 = SCHEDULE2_2025.field("18")
    line_21 = SCHEDULE2_2025.field("21")

    assert line_1z.operation == "sum"
    assert line_3.dependencies == ("1z", "2")
    assert line_7.dependencies == ("5", "6")
    assert line_18.operation == "sum"
    assert "17z.amount" in line_18.dependencies
    assert line_21.operation == "sum"
    assert set(line_21.dependencies) == {"4", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "18", "19"}


def test_schedule2_checkboxes_and_external_form_references_are_typed() -> None:
    assert SCHEDULE2_2025.field("1e.i").data_type.value == "boolean"
    assert SCHEDULE2_2025.field("4.exemption.4361").data_type.value == "boolean"
    assert SCHEDULE2_2025.field("8.not_required").data_type.value == "boolean"
    assert "Form 6251" in SCHEDULE2_2025.field("2").external_references
