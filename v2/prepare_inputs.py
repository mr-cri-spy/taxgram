"""Private 2025 MFJ input-only preparation. Use trusted local PDFs only."""
import argparse
import io
import json
import os
import zipfile
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote

from pypdf import PdfReader, PdfWriter
from engine import Engine, KG, T, knowledge, node
from form_pdf import FORMS, SLOTS_1040, OTHER_SLOTS, page_with_values
from independent_checks import check_operation
from mfj_adapter import extract, normalize, payroll_facts, evidence_index
from review_packet import packet
from rdflib import URIRef

ROOT = Path(__file__).parent
SUPPORTED = {'W-2','1099-INT','1099-DIV','FORM 1099-B','SCHEDULE K-1',
             'Contribution','Medical','Property tax','FORM 1098','FORM 5498-SA'}


def label(uri):
    return unquote(str(uri).rsplit('/', 1)[-1])


def prepare(archive):
    dataset = knowledge()
    graph = dataset.graph(KG)
    engine = Engine(dataset)
    with zipfile.ZipFile(archive) as z:
        members = [m for m in z.infolist() if not m.is_dir()]
        if not members or len(members) > 100 or sum(m.file_size for m in members) > 100_000_000:
            raise ValueError('Empty or oversized source archive')
        if len({m.filename for m in members}) != len(members):
            raise ValueError('Duplicate source archive paths')
        for member in z.infolist():
            if member.is_dir():
                continue
            parts = member.filename.split('/')
            if (member.file_size > 20_000_000 or not member.filename.lower().endswith('.pdf')
                    or any(p in ('', '.', '..') for p in parts) or '\\' in member.filename
                    or member.flag_bits & 1):
                raise ValueError('Invalid source PDF archive member')
            folders = parts[:-1]
            if folders.count('2025-FromAccount') != 1 or any(
                    'toaccount' in part.lower() for part in folders):
                raise ValueError('Supply only the 2025-FromAccount folder')
    docs = extract(archive)
    if any(d['form'] not in SUPPORTED or d.get('correction') or d.get('related')
           for d in docs):
        raise ValueError('Resolve unknown, corrected or overlapping documents first')
    report = packet(docs)
    report.update(status='incomplete', filing_status='MFJ', holds={}, steps={},
                  evidence=evidence_index(docs), inputs={}, fields={}, rendered={},
                  created_at=datetime.now(timezone.utc).isoformat(),
                  versions={name:sha256((ROOT/name).read_bytes()).hexdigest()
                            for name in ('knowledge.trig','payroll_rules.py','engine.py',
                                         'mfj_adapter.py','prepare_inputs.py')})
    facts = normalize(docs, provisional=True)
    try:
        facts.update(payroll_facts(docs, provisional=True))
    except ValueError as exc:
        report['holds']['payroll'] = str(exc)
    for key, value in facts.items():
        if not report['evidence'].get(key):
            raise ValueError('Missing source locator for ' + key)
        report['inputs'][key] = value
    values = {str(node(k)):v for k,v in facts.items()}
    report['fields'].update({k:v for k,v in facts.items() if k.startswith('1040 ')})
    # Request income and payroll outputs. Never substitute zero for a missing leaf.
    for target in ('D 16','1040 7a','E 30','1040 8','1040 9','SE 12','SE 13','8959 18'):
        if target == '1040 7a' and report['fields'].get('D 16', -1) < 0:
            report['holds'][target] = 'Review capital loss limitations'
            continue
        try:
            result = engine.run(target, facts)
        except ValueError as exc:
            report['holds'][target] = unquote(str(exc)).replace(str(node('')), '')
            continue
        for step in result['trace']:
            rule = URIRef(step['rule'])
            op = str(graph.value(rule, T.operation))
            operands = [values[x] for x in step['inputs']]
            if check_operation(op, operands) != step['cents']:
                raise ValueError('Arithmetic disagreement')
            values[step['field']] = step['cents']
            key = label(step['field'])
            report['fields'][key] = step['cents']
            report['steps'][key] = dict(step, operation=op, operands=list(map(label,step['inputs'])),
                version=str(graph.value(rule,T.version)), valid_from=str(graph.value(rule,T.validFrom)),
                valid_to_exclusive=str(graph.value(rule,T.validTo)), arithmetic_checked=True)
    report['holds']['return'] = 'Resolve open decisions and verify all form requirements before completion'
    return report


def render(report):
    writer = PdfWriter()
    layouts = {'f1040':{'1040 '+k:v for k,v in SLOTS_1040.items()}, **OTHER_SLOTS}
    for form, mapping in layouts.items():
        keys = sorted(set(mapping) & report['fields'].keys())
        if not keys:
            continue
        reader = PdfReader(FORMS / (form+'.pdf'))
        report['rendered'][form] = keys
        for i, page in enumerate(reader.pages):
            slots = {}
            for key in keys:
                page_id, slot = mapping[key]
                if page_id == i:
                    cents = report['fields'][key]
                    if cents % 100:
                        raise ValueError('Whole-dollar review required for '+key)
                    slots[slot] = cents
            writer.add_page(page_with_values(page, slots, private_draft=True))
    report['unrendered'] = sorted(set(report['fields']).difference(*report['rendered'].values()))
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    report = prepare(args.archive)
    pdf = render(report)
    report['pdf_sha256'] = sha256(pdf).hexdigest()
    args.output.mkdir(mode=0o700)
    for name, data in [('incomplete.pdf',pdf),('review.json',json.dumps(report,indent=2).encode())]:
        with os.fdopen(os.open(args.output/name, os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'wb') as f:
            f.write(data)
    print('Incomplete draft. Review all holds in review.json before relying on amounts.')


if __name__ == '__main__':
    main()
