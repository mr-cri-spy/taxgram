from taxgram.forms import FORM1040_2025, CatalogStatus


def test_2025_form1040_catalog_has_unique_source_backed_fields() -> None:
    assert FORM1040_2025.validate() == []
    assert len(FORM1040_2025.fields) == 189
    assert all(field.tax_year == 2025 for field in FORM1040_2025.fields)
    assert all(field.source_id == FORM1040_2025.source_id for field in FORM1040_2025.fields)
    assert all(field.status is CatalogStatus.EXTRACTED for field in FORM1040_2025.fields)


def test_2025_form1040_line_9_dependencies_match_printed_form() -> None:
    line_9 = FORM1040_2025.field("9")
    assert line_9.operation == "sum"
    assert line_9.dependencies == ("1z", "2b", "3b", "4b", "5b", "6b", "7a", "8")


def test_2025_form1040_schedule_references_remain_external() -> None:
    line_8 = FORM1040_2025.field("8")
    assert line_8.external_references == ("Schedule 1, line 10",)
    assert line_8.dependencies == ()


def test_2025_form1040_checkbox_subfields_are_separate() -> None:
    from taxgram.forms import FieldDataType

    assert FORM1040_2025.field("3c.1").data_type is FieldDataType.BOOLEAN
    assert FORM1040_2025.field("3c.2").data_type is FieldDataType.BOOLEAN
    assert FORM1040_2025.field("4c.1").data_type is FieldDataType.BOOLEAN
    assert FORM1040_2025.field("12d-you-born").data_type is FieldDataType.BOOLEAN
    assert FORM1040_2025.field("16-8814").data_type is FieldDataType.BOOLEAN
    assert FORM1040_2025.field("35c-checking").data_type is FieldDataType.BOOLEAN


def test_form1040_catalog_models_identity_filing_status_and_all_four_dependents() -> None:
    assert len(FORM1040_2025.fields) == 189
    assert FORM1040_2025.field("identity.taxpayer.ssn").data_type.value == "ssn"
    assert FORM1040_2025.field("filing_status.married_filing_jointly").data_type.value == "boolean"
    assert FORM1040_2025.field("digital_assets.yes").data_type.value == "boolean"
    assert FORM1040_2025.field("dependent.4.ssn").data_type.value == "ssn"
    assert FORM1040_2025.field("dependent.4.child_tax_credit").data_type.value == "boolean"
    assert FORM1040_2025.field("third_party_designee.pin").page == 2
    assert FORM1040_2025.field("preparer.firm_ein").page == 2


def test_form1040_catalog_captures_special_filing_markers_and_tax_period() -> None:
    assert len(FORM1040_2025.fields) == 189
    assert FORM1040_2025.field("tax_year.begin_date").data_type.value == "date"
    assert FORM1040_2025.field("special_filing.section_3019100_2").data_type.value == "boolean"
    assert FORM1040_2025.field("special_filing.deceased_taxpayer_date").data_type.value == "date"
    assert FORM1040_2025.field("special_filing.combat_zone").data_type.value == "boolean"
