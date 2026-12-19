from taxgram.schedule_d import SCHEDULED_2025, SCHEDULED_SOURCE_ID


def test_2025_schedule_d_catalog_has_unique_source_backed_fields() -> None:
    assert SCHEDULED_2025.validate() == []
    assert len(SCHEDULED_2025.fields) == 49
    assert all(field.tax_year == 2025 for field in SCHEDULED_2025.fields)
    assert all(field.source_id == SCHEDULED_SOURCE_ID for field in SCHEDULED_2025.fields)


def test_schedule_d_short_term_long_term_and_summary_dependencies() -> None:
    assert set(SCHEDULED_2025.field("1a.gain_loss").dependencies) == {
        "1a.proceeds", "1a.cost_basis", "1a.adjustments"
    }
    assert set(SCHEDULED_2025.field("7").dependencies) == {
        "1a.gain_loss", "1b.gain_loss", "2.gain_loss", "3.gain_loss", "4", "5", "6"
    }
    assert set(SCHEDULED_2025.field("15").dependencies) == {
        "8a.gain_loss", "8b.gain_loss", "9.gain_loss", "10.gain_loss", "11", "12", "13", "14"
    }
    assert set(SCHEDULED_2025.field("16").dependencies) == {"7", "15"}
    assert SCHEDULED_2025.field("21").operation == "min_loss_limit_3000_or_1500_mfs"


def test_schedule_d_conditional_tax_and_qualified_dividend_fields_are_typed() -> None:
    assert SCHEDULED_2025.field("qof_disposition").data_type.value == "boolean"
    assert SCHEDULED_2025.field("17").data_type.value == "boolean"
    assert SCHEDULED_2025.field("20").data_type.value == "boolean"
    assert SCHEDULED_2025.field("22").data_type.value == "boolean"
