from taxgram.schedule_e import SCHEDULEE_2025, SCHEDULEE_SOURCE_ID


def test_2025_schedule_e_catalog_has_unique_source_backed_fields() -> None:
    assert SCHEDULEE_2025.validate() == []
    assert len(SCHEDULEE_2025.fields) == 147
    assert all(field.tax_year == 2025 for field in SCHEDULEE_2025.fields)
    assert all(field.source_id == SCHEDULEE_SOURCE_ID for field in SCHEDULEE_2025.fields)


def test_schedule_e_rental_royalty_and_summary_dependencies() -> None:
    assert len(SCHEDULEE_2025.field("20.A").dependencies) == 15
    assert set(SCHEDULEE_2025.field("21.A").dependencies) == {"3.A", "4.A", "20.A"}
    assert set(SCHEDULEE_2025.field("22.A").dependencies) == {"21.A"}
    assert set(SCHEDULEE_2025.field("24").dependencies) == {"21.A", "21.B", "21.C"}
    assert len(SCHEDULEE_2025.field("25").dependencies) == 6
    assert set(SCHEDULEE_2025.field("26").dependencies) == {"24", "25"}


def test_schedule_e_partnership_trust_remic_and_summary_dependencies() -> None:
    assert SCHEDULEE_2025.field("28.A.ein").data_type.value == "text"
    assert SCHEDULEE_2025.field("28.A.basis_required").data_type.value == "boolean"
    assert set(SCHEDULEE_2025.field("30").dependencies) == {"29a.h", "29a.k"}
    assert set(SCHEDULEE_2025.field("31").dependencies) == {"29b.g", "29b.i", "29b.j"}
    assert set(SCHEDULEE_2025.field("37").dependencies) == {"35", "36"}
    assert set(SCHEDULEE_2025.field("39").dependencies) == {"38.d", "38.e"}
    assert set(SCHEDULEE_2025.field("41").dependencies) == {"26", "32", "37", "39", "40"}
