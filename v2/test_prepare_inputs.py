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


def synthetic_docs():
    def doc(i, form, *, facts=None, path=None, payroll=None):
        return dict(role='input', digest=f'{i:064x}', revision=i, form=form,
                    identity_known=True, facts={k: {'cents': v} for k,v in (facts or {}).items()},
                    path=path or {}, payroll=payroll or {})
    return [
        doc(1, 'W-2', facts={'1a':5000000,'25a':250000},
            payroll={'ss':5000000,'med':5000000,'prior_owner':[]}),
        doc(2, 'W-2', facts={'1a':5000000,'25a':250000},
            payroll={'ss':5000000,'med':5000000,'prior_owner':[]}),
        doc(3, '1099-INT', facts={'2b':100000}),
        doc(4, '1099-DIV', facts={'3a':50000,'3b':60000}, path={'DIV 2a':10000}),
        doc(5, 'FORM 1099-B', path={'code':'A','supported':True,'proceeds':100000,'basis':80000}),
        doc(6, 'FORM 1099-B', path={'code':'D','supported':True,'proceeds':200000,'basis':150000}),
        doc(7, 'SCHEDULE K-1', path={'1':300000,'4c':100000,'2':0},
            payroll={'se':100000,'prior_owner':[1]}),
        doc(8, 'SCHEDULE K-1', path={'1':0,'4c':0,'2':-100000},
            payroll={'se':0,'prior_owner':[2]}),
    ]


def source_zip():
    data = io.BytesIO()
    with zipfile.ZipFile(data, 'w') as archive:
        archive.writestr('2025-FromAccount/synthetic.pdf', b'fixture extraction stub')
    return data


def synthetic_review(docs):
    import json
    from pathlib import Path
    review = json.loads(Path(prep.ROOT / 'extended-review-template.json').read_text())
    for key, value in review.items():
        if isinstance(value, dict):
            value.update(dollars=0, evidence='Invented test evidence only')
        elif type(value) is bool:
            review[key] = True
    review.update(reviewer='Synthetic reviewer', source_manifest=source_manifest(docs),
                  rental_is_qbi=False, standard_age_blind_count=0)
    review['qbi_allocable_se_deduction']['dollars'] = 71
    return review


def test_reviewed_source_execution_generates_draft(monkeypatch):
    docs = synthetic_docs()
    monkeypatch.setattr(prep, 'extract', lambda _: docs)
    report = prep.prepare(source_zip(), review=synthetic_review(docs))
    assert report['filing_ready'] is False
    assert report['status'] == 'reviewer-assisted draft'
    assert report['fields']['1040 9'] == 10640000
    assert report['fields']['1040 10'] == 7100
    assert report['fields']['1040 11a'] == 10632900
    assert report['fields']['1040 33'] == 500000
    assert report['fields']['1040 37'] == max(0, report['fields']['1040 24'] - 500000)
    assert all(step['arithmetic_checked'] for step in report['reviewed_trace'])
    assert '1040' in report['candidate_required_forms']
    assert '1040 9' not in report['holds']
    assert 'return' in report['holds']
    pdf = PdfReader(io.BytesIO(prep.render(report)))
    assert '106,400' in pdf.pages[0].extract_text()
    assert all('DO NOT FILE' in page.extract_text() for page in pdf.pages)


def test_stale_review_rejected_before_normalization(monkeypatch):
    docs = synthetic_docs()
    review = synthetic_review(docs)
    review['source_manifest'] = ['f'*64]
    monkeypatch.setattr(prep, 'extract', lambda _: docs)
    monkeypatch.setattr(prep, 'normalize', lambda *a, **kw: pytest.fail('Normalized stale review'))
    with pytest.raises(ValueError, match='stale'):
        prep.prepare(source_zip(), review=review)


def test_missing_reviewed_decision_is_not_zero(monkeypatch):
    docs = synthetic_docs()
    review = synthetic_review(docs)
    review['medical_expenses']['dollars'] = None
    monkeypatch.setattr(prep, 'extract', lambda _: docs)
    with pytest.raises(ValueError, match='medical_expenses'):
        prep.prepare(source_zip(), review=review)


def test_comparator_flags_missing_and_unmapped_fields():
    from compare_inputs import compare_mapped
    report = {'rendered': {'f1040': ['1040 1a'], 'f8995': ['8995 15']},
              'fields': {'1040 1a': 10000, '8995 15': 200}}
    rows = compare_mapped(report, {'f1040': {'f1_47[0]': '100', 'f1_59[0]': '0'}})
    assert rows == {'1040 1a':'match', '8995 15':'unsupported_mapping',
                    '1040 2b':'missing_candidate'}


@pytest.mark.parametrize("code", ["B", "E", "A", None])
def test_extra_trade_blocks_source_execution(monkeypatch, code):
    docs = synthetic_docs()
    docs.append(dict(role="input", digest="9"*64, revision=9,
                     form="FORM 1099-B", identity_known=True,
                     path={"code": code, "supported": False,
                           "proceeds": 900000, "basis": 100000}))
    monkeypatch.setattr(prep, "extract", lambda _: docs)
    with pytest.raises(ValueError, match="Unsupported trade inventory"):
        prep.prepare(source_zip())


@pytest.mark.parametrize("key,value", [
    ("proceeds", None), ("basis", None), ("basis", True), ("proceeds", "100"),
])
def test_invalid_trade_amounts_block_execution(monkeypatch, key, value):
    docs = synthetic_docs()
    docs[4]["path"][key] = value
    monkeypatch.setattr(prep, "extract", lambda _: docs)
    with pytest.raises(ValueError, match="Missing or invalid trade amounts"):
        prep.prepare(source_zip())


@pytest.mark.parametrize("failure", ["mismatch", "unknown", "invalid"])
def test_failed_independent_check_aborts_preparation(monkeypatch, failure):
    docs = synthetic_docs()
    monkeypatch.setattr(prep, "extract", lambda _: docs)

    def reject(operation, operands):
        if failure == "invalid":
            raise ValueError("independent calculation rejected")
        return None if failure == "unknown" else 999999999

    monkeypatch.setattr(prep, "check_operation", reject)
    with pytest.raises(prep.ArithmeticVerificationError):
        prep.prepare(source_zip())


def test_comparison_coverage_discloses_omitted_fields_and_forms():
    from compare_inputs import coverage_summary
    report = {
        'fields': {'1040 1a': 10000, 'D 7': 2000, '8995 15': 300,
                   '8960 17': 400},
        'rendered': {'f1040': ['1040 1a'], 'f1040sd': ['D 7'],
                     'f8995': ['8995 15']},
        'candidate_required_forms': ['1040', '8960'],
    }
    found = {'f1040': {'f1_47[0]': '100'}, 'f1040se': {}}
    rows = {'1040 1a': 'match', 'D 7': 'unpaired',
            '8995 15': 'unsupported_mapping'}
    coverage = coverage_summary(report, found, rows, 2)
    assert coverage['computed_not_rendered'] == ['8960 17']
    assert coverage['computed_field_count'] == 4
    assert coverage['rendered_field_count'] == 3
    assert coverage['draft_forms_without_reference_mapping'] == ['f8995']
    assert coverage['mapped_draft_forms_missing_reference'] == ['f1040sd']
    assert coverage['recognized_reference_forms_not_rendered'] == ['f1040se']
    assert coverage['recognized_reference_forms_without_widgets'] == ['f1040se']
    assert coverage['unmapped_reference_document_count'] == 2


def test_comparator_counts_unrecognized_reference_documents(tmp_path, monkeypatch):
    import json
    from hashlib import sha256
    from types import SimpleNamespace
    import compare_inputs as comparator
    pdf = b'candidate draft'
    (tmp_path / 'incomplete.pdf').write_bytes(pdf)
    (tmp_path / 'review.json').write_text(json.dumps({
        'year': 2025, 'filing_ready': False, 'pdf_sha256': sha256(pdf).hexdigest(),
        'rendered': {'f1040': ['1040 1a']}, 'fields': {'1040 1a': 10000},
    }))
    data = io.BytesIO()
    with zipfile.ZipFile(data, 'w') as z:
        z.writestr('2025-ToAccount/unknown.pdf', b'unknown')
    monkeypatch.setattr(comparator, 'PdfReader', lambda _: SimpleNamespace(
        pages=[SimpleNamespace(extract_text=lambda: 'Unmapped 2025 document')]))
    result = comparator.compare(tmp_path, data)
    assert result['coverage']['unmapped_reference_document_count'] == 1
    assert result['fields']['1040 1a'] == 'unpaired'
    assert result['full_return_validated'] is False


def test_source_plan_traces_missing_decision_and_renders_trade_gains(monkeypatch):
    from compare_inputs import compare_mapped
    monkeypatch.setattr(prep, 'extract', lambda _: synthetic_docs())
    report = prep.prepare(source_zip())
    assert report['source_plan']['missing']['1040 9'] == ['Allowed rental']
    assert '1040 9' not in report['fields']
    assert '1040 9' in report['holds']
    assert report['fields']['1040 7a'] == 80000
    assert report['steps']['SE 12']['arithmetic_checked'] is True
    pdf = PdfReader(io.BytesIO(prep.render(report)))
    assert {'D 1b', 'D 8b'} <= set(report['rendered']['f1040sd'])
    # Two 1040 pages precede Schedule D. Check the flattened amounts by position.
    amounts = []
    pdf.pages[2].extract_text(visitor_text=lambda s, cm, tm, *args:
                              amounts.append((s.strip(), round(tm[5]))) if tm[4] > 500 else None)
    assert any(s == '200' and 479 <= y < 492 for s, y in amounts)
    assert any(s == '500' and 191 <= y < 204 for s, y in amounts)
    rows = compare_mapped(report, {'f1040sd': {'f1_10[0]': '200', 'f1_30[0]': '501'}})
    assert rows['D 1b'] == 'match'
    assert rows['D 8b'] == 'difference'
    assert report['filing_ready'] is False


def test_graph_planner_discovers_new_dependency_and_ignores_disconnected_rules():
    from types import SimpleNamespace
    def rules():
        return {prep.node(key): (None, list(map(prep.node, args))) for key, args in {
            'D new': ['trade'], 'D later': ['D new', 'basis', 'cost'],
            'SE unrelated': ['earnings']}.items()}
    engine = SimpleNamespace(active_rules=rules)
    plan = prep.source_plan(engine, {'trade': 0})
    assert plan == {'targets': ['D new'], 'missing': {'D later': ['basis', 'cost']}}
    assert prep.source_plan(engine, {'trade': 0, 'basis': 0, 'cost': 0}) == {
        'targets': ['D later'], 'missing': {}}


def test_source_plan_preserves_capital_loss_hold(monkeypatch):
    docs = synthetic_docs()
    docs[4]['path']['basis'] = 300000
    monkeypatch.setattr(prep, 'extract', lambda _: docs)
    report = prep.prepare(source_zip())
    assert report['fields']['D 16'] < 0
    assert '1040 7a' not in report['fields']
    assert 'capital loss' in report['holds']['1040 7a']
    assert '1040 9' not in report['fields']


def test_covered_sales_pdf_coordinates_and_reference_totals(monkeypatch):
    from compare_inputs import compare_mapped
    docs = synthetic_docs()
    monkeypatch.setattr(prep, 'extract', lambda _: docs)
    report = prep.prepare(source_zip(), synthetic_review(docs))
    pdf = PdfReader(io.BytesIO(prep.render(report)))
    assert report['rendered']['f8949'] == ['8949 A', '8949 D']
    assert '8949 details' in report['holds']
    assert report['filing_ready'] is False
    assert not {'8949 A', '8949 D'}.intersection(report['unrendered'])

    def placements(page):
        items = []
        page.extract_text(visitor_text=lambda s, cm, tm, *args:
                          items.append((s.strip(), round(tm[4]), round(tm[5]))))
        return items

    schedule = placements(pdf.pages[2])
    for page, y, line_y, proceeds, basis, gain in (
        (pdf.pages[-2], 74, 482, '1,000', '800', '200'),
        (pdf.pages[-1], 110, 194, '2,000', '1,500', '500'),
    ):
        assert 'Synthetic covered sale' not in page.extract_text()
        items = placements(page)
        assert ('X', 52, y + 457) in items
        for row in (y, y + 300):
            for value, left, right in ((proceeds, 273, 338), (basis, 338, 403), (gain, 511, 576)):
                assert any(s == value and left <= x < right and h == row for s, x, h in items)
        for value, left, right in ((proceeds, 270, 360), (basis, 360, 430), (gain, 504, 576)):
            assert any(s == value and left <= x < right and h == line_y for s, x, h in schedule)
    rows = compare_mapped(report, {'f8949': {'f1_95[0]': '200', 'f2_95[0]': '499'}})
    assert rows['8949 A'] == 'match'
    assert rows['8949 D'] == 'difference'


def test_sales_fail_closed_on_missing_fractional_or_inconsistent_amounts(monkeypatch):
    monkeypatch.setattr(prep, 'extract', lambda _: synthetic_docs())
    report = prep.prepare(source_zip())
    for group, key, value in [('inputs', 'A proceeds', None), ('inputs', 'D proceeds', 1),
                              ('fields', '8949 D', 0), ('fields', 'D 1b', 0)]:
        with monkeypatch.context() as patch:
            patch.setitem(report[group], key, value)
            with pytest.raises(ValueError):
                prep.render(report)
            assert report['rendered'] == {}
