"""Compare frozen review amounts without calling the preparation engine."""
import argparse
import io
import json
import zipfile
from hashlib import sha256
from pathlib import Path
from collections import Counter
from pypdf import PdfReader
from validate_draft import cents, SLOTS

# Independent reference locations for the supported layouts.
MAP = {
    'f1040': ('Individual Income Tax Return', {'1040 '+k:v for k,v in SLOTS.items()}),
    'f8949': ('Sales and Other Dispositions of Capital Assets', {'8949 A':'f1_95', '8949 D':'f2_95'}),
    'f1040sd': ('Capital Gains and Losses', {'D 1b':'f1_10','D 7':'f1_22','D 8b':'f1_30','D 13':'f1_41','D 15':'f1_43','D 16':'f2_1'}),
    'f1040se': ('Supplemental Income and Loss', {'E 30':'f2_45'}),
    'f1040sse': ('Self-Employment Tax', {'SE '+line:'f1_'+slot for line,slot in
                zip('4a 6 8a 9 10 11 12 13'.split(),'7 12 17 18 19 20 21 22'.split())}),
}


def compare(folder, reference):
    report = json.loads((folder/'review.json').read_text())
    if report['year'] != 2025 or report['filing_ready'] is not False or not report['rendered']:
        raise ValueError('Expected incomplete 2025 report')
    if sha256((folder/'incomplete.pdf').read_bytes()).hexdigest() != report['pdf_sha256']:
        raise ValueError('PDF changed after generation')
    found = {}
    unmapped_documents = 0
    with zipfile.ZipFile(reference) as z:
        entries = [x for x in z.infolist() if not x.is_dir()]
        if not entries or len(entries)>100 or sum(x.file_size for x in entries)>100_000_000:
            raise ValueError('Empty or oversized reference')
        if len({x.filename.casefold() for x in entries}) != len(entries):
            raise ValueError('Duplicate reference archive paths')
        for item in entries:
            parts = item.filename.split('/')
            folders = parts[:-1]
            if (folders.count('2025-ToAccount') != 1
                    or any('fromaccount' in part.lower() for part in folders)
                    or any(part in ('', '.', '..') for part in parts)
                    or '\\' in item.filename or item.flag_bits & 1
                    or not item.filename.lower().endswith('.pdf')
                    or item.file_size > 20_000_000):
                raise ValueError('Expected only the separate validation folder')
            pdf = PdfReader(io.BytesIO(z.read(item)))
            heading = ' '.join((pdf.pages[0].extract_text() or '').split())
            candidates = [form for form, (title, _) in MAP.items()
                          if title in heading[:350] and '2025' in heading]
            if not candidates:
                unmapped_documents += 1
                continue
            if len(candidates) != 1 or candidates[0] in found:
                raise ValueError('Ambiguous reference form')
            found[candidates[0]] = pdf.get_form_text_fields() or {}
    rows = compare_mapped(report, found)
    return dict(fields=rows, coverage=coverage_summary(report, found, rows, unmapped_documents),
                full_return_validated=False)


def coverage_summary(report, found, rows, unmapped_documents):
    """Describe bounded comparison coverage, not tax or PDF correctness."""
    rendered = {key for keys in report['rendered'].values() for key in keys}
    computed = set(report['fields'])
    draft_forms = set(report['rendered'])
    reference_forms = set(found)
    return {
        'computed_field_count': len(computed),
        'rendered_field_count': len(rendered),
        'computed_not_rendered': sorted(computed - rendered),
        'comparison_status_counts': dict(sorted(Counter(rows.values()).items())),
        'draft_forms_without_reference_mapping': sorted(draft_forms - set(MAP)),
        'mapped_draft_forms_missing_reference': sorted((draft_forms & set(MAP)) - reference_forms),
        'recognized_reference_forms_not_rendered': sorted(reference_forms - draft_forms),
        'recognized_reference_forms_without_widgets': sorted(k for k, v in found.items() if not v),
        'unmapped_reference_document_count': unmapped_documents,
        'candidate_required_forms': report.get('candidate_required_forms', []),
        'scope': 'Report amounts only; form completeness, PDF placement and tax correctness not established.',
    }


def compare_mapped(report, found):
    rows = {}
    for form, keys in report['rendered'].items():
        mapping = MAP.get(form, ('', {}))[1]
        for key in keys:
            slot = mapping.get(key)
            if slot is None:
                rows[key] = 'unsupported_mapping'
                continue
            raw = found.get(form, {}).get(slot + '[0]')
            amount = cents(raw)
            rows[key] = ('unpaired' if raw is None or not str(raw).strip() else
                         'invalid_reference' if amount is None else
                         'match' if amount == report['fields'][key] else 'difference')
    for form, widgets in found.items():
        for key, slot in MAP[form][1].items():
            raw = widgets.get(slot + '[0]')
            if key not in rows and raw is not None and str(raw).strip():
                rows[key] = 'missing_candidate'
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('reference',type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.folder,args.reference),indent=2))
