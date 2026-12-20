from taxgram.schedule2 import SCHEDULE2_2025, SCHEDULE2_SOURCE_ID


def test_2025_schedule2_catalog_has_unique_source_backed_fields() -> None:
    assert SCHEDULE2_2025.validate() == []
    assert len(SCHEDULE2_2025.fields) == 62
    assert all(field.tax_year == 2025 for field in SCHEDULE2_2025.fields)
    assert all(field.source_id == SCHEDULE2_SOURCE_ID for field in SCHEDULE2_2025.fields)


def test_schedule2_part_i_tax_additions_and_part_ii_subtotals() -> None:
    assert set(SCHEDULE2_2025.field("1z").dependencies) == {
        "1a", "1b", "1c", "1d", "1e.amount", "1f.amount", "1y.amount"
    }
    assert set(SCHEDULE2_2025.field("3").dependencies) == {"1z", "2"}
    assert set(SCHEDULE2_2025.field("7").dependencies) == {"5", "6"}
    assert set(SCHEDULE2_2025.field("18").dependencies) == {
        "17a.amount", "17b", "17c", "17d", "17e", "17f", "17g", "17h",
        "17i", "17j", "17k", "17l", "17m", "17n", "17o", "17p", "17q", "17z.amount"
    }
    assert set(SCHEDULE2_2025.field("21").dependencies) == {
        "4", "7", "8", "9", "11", "12", "13", "14", "15", "16", "18", "19"
    }


def test_schedule2_checkboxes_and_description_fields_are_typed() -> None:
    assert SCHEDULE2_2025.field("1e.1a").data_type.value == "boolean"
    assert SCHEDULE2_2025.field("1f.2a").data_type.value == "boolean"
    assert SCHEDULE2_2025.field("4.exemption_4361").data_type.value == "boolean"
    assert SCHEDULE2_2025.field("17z.description").data_type.value == "text"



def test_schedule2_taxpayer_identity_header_fields_are_typed() -> None:
    assert SCHEDULE2_2025.field("header.name").data_type.value == "text"
    assert SCHEDULE2_2025.field("header.ssn").data_type.value == "ssn"


def test_schedule2_reserved_line_10_is_cataloged_but_not_calculated() -> None:
    line = SCHEDULE2_2025.field("10")
    assert line.label == "Reserved for future use"
    assert line.dependencies == ()
    assert line.operation is None
