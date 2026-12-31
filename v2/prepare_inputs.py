"""Private 2025 MFJ input-only preparation. Use trusted local PDFs only."""
import argparse
from graphlib import TopologicalSorter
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
from form_pdf import FORMS, SLOTS_1040, OTHER_SLOTS, page_with_values, covered_sales
from independent_checks import check_operation
from mfj_adapter import extract, normalize, payroll_facts, rental_facts, evidence_index
from review_manifest import validate_binding
from extended_draft import generate_extended
from review_packet import packet
from rdflib import URIRef

ROOT = Path(__file__).parent
SUPPORTED = {'W-2','1099-INT','1099-DIV','FORM 1099-B','SCHEDULE K-1',
             'Contribution','Medical','Property tax','FORM 1098','FORM 5498-SA'}


def label(uri):
    return unquote(str(uri).rsplit('/', 1)[-1])


class ArithmeticVerificationError(RuntimeError):
    """A calculation failed independent verification; do not emit a draft."""


class CheckedEngine(Engine):
    """Independently check every step using only this run's starting facts."""
    def run(self, target, facts):
        result = super().run(target, facts)
        values = {str(node(k)): v for k, v in facts.items()}
        for step in result['trace']:
            rule = URIRef(step['rule'])
            op = str(self.g.value(rule, T.operation))
            operands = [values[x] for x in step['inputs']]
            try:
                checked = check_operation(op, operands)
            except ValueError as exc:
                raise ArithmeticVerificationError('Independent check could not verify operation: ' + op) from exc
            if type(checked) is not int or checked != step['cents']:
                raise ArithmeticVerificationError('Arithmetic disagreement or unsupported operation: ' + op)
            values[step['field']] = step['cents']
            step.update(operation=op, operand_cents=operands, arithmetic_checked=True,
                        version=str(self.g.value(rule, T.version)),
                        valid_from=str(self.g.value(rule, T.validFrom)),
                        valid_to_exclusive=str(self.g.value(rule, T.validTo)))
        return result


# Only these field families are supported before a reviewer supplies decisions.
# A rule's presence in the graph alone does not establish filing applicability.
SOURCE_FAMILIES = ('8949 ', 'D ', 'E ', 'Sch 1 ', 'SE ', '8959 ')
INCOME_LINES = {'1040 7a', '1040 8', '1040 9'}


def source_plan(engine, facts):
    """Follow active dependencies, retaining all missing leaves per affected field."""
    rules = engine.active_rules()
    deps = {label(out): tuple(map(label, args)) for out, (_, args) in rules.items()}
    touched = set(facts)
    missing = {}
    ready = []
    for field in TopologicalSorter(dict(sorted(deps.items()))).static_order():
        if field not in deps:
            missing[field] = set() if field in facts else {field}
            continue
        args = deps[field]
        missing[field] = set().union(*(missing[arg] for arg in args))
        if not touched.intersection(args):
            continue
        touched.add(field)
        if field.startswith(SOURCE_FAMILIES) or field in INCOME_LINES:
            ready.append(field)
    # Execute the furthest reachable fields. Each checked trace includes its ancestors.
    runnable = {key for key in ready if not missing[key]}
    consumed = {arg for key in runnable for arg in deps[key]}
    # Preserve D 16 as a checkpoint before passing any gain to Form 1040.
    targets = [key for key in ready if key in runnable and
               (key not in consumed or key == 'D 16')]
    return dict(targets=targets, missing={k: sorted(missing[k]) for k in ready if missing[k]})


def prepare(archive, review=None):
    dataset = knowledge()
    graph = dataset.graph(KG)
    engine = CheckedEngine(dataset)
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
    if review is not None:
        validate_binding(review, docs)
    report = packet(docs)
    report.update(status='incomplete', filing_status='MFJ', holds={}, steps={},
                  evidence=evidence_index(docs), inputs={}, fields={}, rendered={},
                  created_at=datetime.now(timezone.utc).isoformat(),
                  versions={name:sha256((ROOT/name).read_bytes()).hexdigest()
                            for name in ('knowledge.trig','payroll_rules.py','engine.py',
                                         'mfj_adapter.py','prepare_inputs.py','extended_draft.py',
                                         'draft.py','independent_checks.py','tax_worksheet.py',
                                         'mfj2025_tax_table.csv','rental_rules.py','qbi_rules.py',
                                         'deduction_rules.py','return_rules.py','form_pdf.py')})
    source_facts = normalize(docs, provisional=True)
    facts = dict(source_facts)
    payroll = None
    try:
        payroll = payroll_facts(docs, provisional=True)
        facts.update(payroll)
    except ValueError as exc:
        report['holds']['payroll'] = str(exc)
    for key, value in facts.items():
        if not report['evidence'].get(key):
            raise ValueError('Missing source locator for ' + key)
        report['inputs'][key] = value
    values = {str(node(k)):v for k,v in facts.items()}
    report['fields'].update({k:v for k,v in facts.items() if k.startswith('1040 ')})
    plan = report['source_plan'] = source_plan(engine, facts)
    for field, leaves in plan['missing'].items():
        report['holds'][field] = 'Missing evidence or decision: ' + ', '.join(leaves)
    for target in plan['targets']:
        if target in ('1040 7a', '1040 9') and report['fields'].get('D 16', -1) < 0:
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
            if step.get('arithmetic_checked') is not True:
                raise ArithmeticVerificationError('Unchecked calculation step')
            values[step['field']] = step['cents']
            key = label(step['field'])
            report['fields'][key] = step['cents']
            report['steps'][key] = dict(step, operation=op, operands=list(map(label,step['inputs'])),
                version=str(graph.value(rule,T.version)), valid_from=str(graph.value(rule,T.validFrom)),
                valid_to_exclusive=str(graph.value(rule,T.validTo)), arithmetic_checked=True)
    if review is not None:
        if payroll is None:
            raise ValueError('Reviewed execution requires supported payroll evidence')
        rental = rental_facts(docs)
        for key, value in rental.items():
            if not report['evidence'].get(key):
                raise ValueError('Missing source locator for ' + key)
            report['inputs'][key] = value
        result = generate_extended(source_facts, payroll, review, rental,
                                   engine_factory=CheckedEngine)
        report['status'] = 'reviewer-assisted draft'
        report['reviewed_decisions'] = review
        report['candidate_required_forms'] = sorted(set(result['required_forms']))
        report['fields'].update(result['calculated_fields_cents'])
        report['fields'].update({'1040 ' + k: v for k, v in result['fields_cents'].items()})
        report['fields']['1040 11b'] = report['fields']['1040 11a']
        report['reviewed_trace'] = result['trace']
        for step in result['trace']:
            key = label(step['field'])
            report['steps'][key] = step
        for key in list(report['holds']):
            if key in report['fields']:
                del report['holds'][key]
        report['holds']['return'] = 'Review all unsupported forms, fields and professional rule approvals before filing'
    else:
        report['holds']['return'] = 'Resolve open decisions and verify all form requirements before completion'
    return report


def render(report):
    writer = PdfWriter()
    layouts = {'f1040':{'1040 '+k:v for k,v in SLOTS_1040.items()}, **OTHER_SLOTS}
    sales = {}
    if {'8949 A', '8949 D'} & report['fields'].keys():
        sales = covered_sales(report.get('inputs', {}), report['fields'])
        layouts['f8949'] = {'8949 A': (0, 'f1_95'), '8949 D': (1, 'f2_95')}
    rendered = {}
    for form, mapping in layouts.items():
        keys = sorted(set(mapping) & report['fields'].keys())
        if not keys:
            continue
        reader = PdfReader(FORMS / (form+'.pdf'))
        rendered[form] = keys
        for i, page in enumerate(reader.pages):
            slots = {}
            for key in keys:
                page_id, slot = mapping[key]
                if page_id == i:
                    cents = report['fields'][key]
                    if cents % 100:
                        raise ValueError('Whole-dollar review required for '+key)
                    slots[slot] = cents
            if form == 'f8949':
                slots.update({slot: v for (page_id, slot), v in sales.items() if page_id == i})
            if form == 'f1040sd' and i == 0 and sales:
                for page_id, start in ((0, 7), (1, 27)):
                    for offset, suffix in enumerate(('91', '92')):
                        slots[f'f1_{start + offset}'] = sales[page_id, f'f{page_id + 1}_{suffix}']
            writer.add_page(page_with_values(page, slots, private_draft=True))
    buf = io.BytesIO()
    writer.write(buf)
    report['rendered'] = rendered
    report['unrendered'] = sorted(set(report['fields']).difference(*rendered.values()))
    if sales:
        report.setdefault('holds', {})['8949 details'] = (
            'Verify both trades and supply property descriptions and acquisition and sale dates before filing.'
        )
    return buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--review', type=Path, help='Private source-manifest-bound reviewer decisions')
    args = parser.parse_args()
    review = json.loads(args.review.read_text()) if args.review else None
    report = prepare(args.archive, review=review)
    pdf = render(report)
    report['pdf_sha256'] = sha256(pdf).hexdigest()
    args.output.mkdir(mode=0o700)
    for name, data in [('incomplete.pdf',pdf),('review.json',json.dumps(report,indent=2).encode())]:
        with os.fdopen(os.open(args.output/name, os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'wb') as f:
            f.write(data)
    print('Incomplete draft. Review all holds in review.json before relying on amounts.')


if __name__ == '__main__':
    main()
