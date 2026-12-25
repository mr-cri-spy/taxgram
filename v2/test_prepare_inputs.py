import io
import zipfile
import pytest
from pypdf import PdfReader
import prepare_inputs as prep
from review_manifest import source_manifest


def test_mixed_archive_rejected_before_parsing(monkeypatch):
    data = io.BytesIO()
    with zipfile.ZipFile(data,'w') as archive:
        archive.writestr('2025-FromAccount/input.pdf',b'input')
        archive.writestr('2025-ToAccount/output.pdf',b'expected')
    monkeypatch.setattr(prep,'extract',lambda _: pytest.fail('Parser called'))
    with pytest.raises(ValueError,match='only'):
        prep.prepare(data)


def test_duplicate_evidence_rejected():
    doc = dict(role='input',digest='f'*64)
    with pytest.raises(ValueError,match='duplicate'):
        source_manifest([doc,doc])


def test_partial_pdf_omits_missing_fields():
    report = dict(fields={'1040 1a':1234500,'SE 12':10000},rendered={})
    pdf = PdfReader(io.BytesIO(prep.render(report)))
    assert set(report['rendered']) == {'f1040','f1040sse'}
    assert '1040 9' not in report['rendered']['f1040']
    assert '12,345' in pdf.pages[0].extract_text()
    assert all('DO NOT FILE' in page.extract_text() for page in pdf.pages)


def test_no_silent_fractional_rounding():
    with pytest.raises(ValueError,match='Whole-dollar'):
        prep.render(dict(fields={'1040 1a':12345},rendered={}))


@pytest.mark.parametrize("names", [[], ["2025-FromAccount/a.txt"],
    ["2025-FromAccount/../a.pdf"], ["2025-FromAccount/a.pdf"] * 2,
    [f"2025-FromAccount/{i}.pdf" for i in range(101)]])
def test_invalid_archive_rejected_before_extraction(monkeypatch, names):
    data = io.BytesIO()
    with zipfile.ZipFile(data, 'w') as archive:
        for name in names:
            archive.writestr(name, b'not parsed')
    monkeypatch.setattr(prep, 'extract', lambda _: pytest.fail('Parser called'))
    with pytest.raises(ValueError):
        prep.prepare(data)
