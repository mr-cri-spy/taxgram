import pytest

from validate_draft import SLOTS, compare_fields, coverage_summary


def widget(line):
    return SLOTS[line] + "[0]"


def test_populated_reference_field_missing_from_draft_is_reported():
    rows = compare_fields({"1a": 10000}, {
        widget("1a"): "100",
        widget("2b"): "25",
        widget("3a"): "",
    })
    assert rows["1a"]["status"] == "match"
    assert rows["2b"] == {
        "candidate_cents": None, "reference_cents": 2500,
        "status": "missing_candidate",
    }
    assert "3a" not in rows
    summary = coverage_summary(rows)
    assert summary["fields_requiring_review"] == ["2b"]
    assert summary["full_return_validated"] is False


def test_blank_zero_and_invalid_reference_remain_distinct():
    rows = compare_fields({"1a": 0, "2b": 0, "3a": 0}, {
        widget("1a"): "0", widget("2b"): " ", widget("3a"): "not a number",
    })
    assert [rows[k]["status"] for k in ("1a", "2b", "3a")] == [
        "match", "unpaired", "invalid_reference",
    ]


def test_empty_candidate_cannot_hide_reference_fields():
    rows = compare_fields({}, {widget("24"): "1,234"})
    assert rows["24"]["status"] == "missing_candidate"
    assert coverage_summary(rows)["status_counts"] == {"missing_candidate": 1}


def test_invalid_candidate_is_rejected():
    with pytest.raises(ValueError):
        compare_fields({"24": True}, {})
    with pytest.raises(ValueError):
        compare_fields({"unknown": 0}, {})
