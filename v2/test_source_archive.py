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
