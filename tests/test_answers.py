from taxgram.exercise_server import sample_review, sample_schedules
from taxgram.answers import answer_book


def test_trace_separates_comparisons():
    d = sample_schedules(support=True)
    a = d["answers"]["1040 9"]
    assert a["inputs"] == [1,2,3,4,5,11,12]
    assert a["references"] == [6,7,8,9,10]
    assert "1040 3a" not in a["trace"]
    assert a["trace"][-1] == "1040 9"
    assert "Allowed rental" in a["trace"]
    assert any("Rental treatment" in issue for issue in a["reasons"])
    assert d["graph"]["nodes"]["1040 9"]["value"] is None
    assert d["answers"]["A 11"]["inputs"] == [13]
    assert d["answers"]["A 11"]["references"] == [16]
    assert d["answers"]["A 11"]["reasons"]


def test_answer_refresh_and_redaction():
    a = sample_schedules()["answers"]["1040 7a"]
    b = sample_schedules(revised=True)["answers"]["1040 7a"]
    assert 6 in a["references"] and 6 not in b["references"]
    assert 13 in b["references"]
    assert any("date differs" in r for r in a["reasons"])
    assert not any("date differs" in r for r in b["reasons"])
    d = sample_review(omit_original=True, corrected=True)
    for doc in d["documents"]:
        doc.update(filename="PRIVATE_FILENAME",digest="SECRET_DIGEST")
    d["ledger"] = {"reason":"PRIVATE_NOTE"}
    answers=answer_book(d)
    assert not any(t in str(answers) for t in ("PRIVATE_FILENAME","SECRET_DIGEST","PRIVATE_NOTE"))
    assert answers["1040 1a"]["inputs"] == [2]
    assert "1040 9" not in answers
    assert not sample_review(second=True)["answers"]


def test_preparer_difference_is_a_warning_only():
    d=sample_schedules()
    node=d["graph"]["nodes"]["1040 7a"]
    node["expected"]=99999
    a=answer_book(d)["1040 7a"]
    assert any("differs from the preparer" in r for r in a["reasons"])
    assert node["value"]==375000
