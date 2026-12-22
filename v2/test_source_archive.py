import io
import zipfile

import pytest

from mfj_adapter import source_archive


def archive(entries):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in entries:
            z.writestr(name, data)
    buf.seek(0)
    return buf


def test_only_input_bytes_are_read(monkeypatch):
    original = zipfile.ZipFile.read
    def guarded(self, name, *args, **kwargs):
        filename = name.filename if isinstance(name, zipfile.ZipInfo) else name
        assert "ToAccount" not in filename
        return original(self, name, *args, **kwargs)
    monkeypatch.setattr(zipfile.ZipFile, "read", guarded)
    result = source_archive(archive([
        ("2025-FromAccount/input.pdf", b"input"),
        ("2025-ToAccount/return.pdf", b"reference"),
    ]))
    with zipfile.ZipFile(result) as z:
        assert z.namelist() == ["2025-FromAccount/input.pdf"]


@pytest.mark.parametrize("name", [
    "2025-FromAccount/2025-ToAccount/file.pdf",
    "2025-FromAccount/../file.pdf",
    "/2025-FromAccount/file.pdf",
    "2025-FromAccount/file.txt",
    "unknown/file.pdf",
])
def test_invalid_or_ambiguous_members_are_rejected(name):
    with pytest.raises(ValueError):
        source_archive(archive([(name, b"synthetic")]))


def test_evidence_index_links_only_contributing_documents():
    from mfj_adapter import evidence_index
    def doc(revision, form, facts=None, path=None, payroll=None):
        return {"revision": revision, "form": form, "role": "input",
                "digest": "synthetic-" + str(revision), "facts": facts or {},
                "path": path or {}, "payroll": payroll or {}}
    docs = [
        doc(1, "W-2", {"1a": {}, "25a": {}}, payroll={"prior_owner": [], "ss": 100, "med": 100}),
        doc(2, "W-2", {"1a": {}, "25a": {}}, payroll={"prior_owner": [], "ss": 200, "med": 200}),
        doc(3, "SCHEDULE K-1", path={"1": 100, "4c": 0, "2": 0},
            payroll={"prior_owner": [1], "se": 100}),
        doc(4, "SCHEDULE K-1", path={"1": 0, "4c": 0, "2": -100},
            payroll={"prior_owner": [2]}),
    ]
    index = evidence_index(docs)
    assert [r["document"] for r in index["Active spouse SS wages"]] == [1]
    assert [r["document"] for r in index["Medicare wages"]] == [1, 2]
    assert [r["document"] for r in index["SE eligible earnings"]] == [3]
    assert [r["document"] for r in index["Rental reported loss"]] == [4]
    assert all(r["state"] == "candidate" for rows in index.values() for r in rows)
    with pytest.raises(ValueError):
        evidence_index([dict(docs[0], role="reference")])
