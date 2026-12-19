from taxgram.schedule_f import SCHEDULEF_2025, SCHEDULEF_SOURCE_ID


def test_2025_schedule_f_catalog_has_unique_source_backed_fields() -> None:
    assert SCHEDULEF_2025.validate() == []
    assert len(SCHEDULEF_2025.fields) == 84
    assert all(field.tax_year == 2025 for field in SCHEDULEF_2025.fields)
    assert all(field.source_id == SCHEDULEF_SOURCE_ID for field in SCHEDULEF_2025.fields)


def test_schedule_f_cash_income_expenses_and_net_profit_dependencies() -> None:
    assert set(SCHEDULEF_2025.field("1c").dependencies) == {"1a", "1b"}
    assert set(SCHEDULEF_2025.field("9").dependencies) == {
        "1c", "2", "3b", "4b", "5a", "5c", "6b", "6d", "7", "8"
    }
    assert len(SCHEDULEF_2025.field("33").dependencies) == 30
    assert set(SCHEDULEF_2025.field("34").dependencies) == {"9", "33"}


def test_schedule_f_accrual_method_totals_and_other_expense_typing() -> None:
    assert set(SCHEDULEF_2025.field("44").dependencies) == {
        "37", "38b", "39b", "40a", "40c", "41", "42", "43"
    }
    assert set(SCHEDULEF_2025.field("47").dependencies) == {"45", "46"}
    assert set(SCHEDULEF_2025.field("49").dependencies) == {"47", "48"}
    assert set(SCHEDULEF_2025.field("50").dependencies) == {"44", "49"}
    assert SCHEDULEF_2025.field("32a.description").data_type.value == "text"
    assert SCHEDULEF_2025.field("32a.amount").data_type.value == "money"
    assert SCHEDULEF_2025.field("36b").data_type.value == "boolean"
