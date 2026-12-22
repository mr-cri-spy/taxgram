"""Local review only. Run python run.py case.zip new_output_folder."""
from pathlib import Path
from collections import Counter
import csv,io,hashlib,json,zipfile,os,argparse
from taxgram.private_case import extract,preview
from taxgram.return_paths import RULES

def load(archive):
    seen={}
    identities={}
    with zipfile.ZipFile(archive) as arc:
        members=[m for m in arc.infolist() if not m.is_dir()]
        if not members or len(members)>100 or sum(m.file_size for m in members)>100_000_000:
            raise ValueError('Invalid document count or archive size')
        for m in sorted(members,key=lambda m:m.filename.lower()):
            folders=set(m.filename.split('/')[:-1])&{'2025-FromAccount','2025-ToAccount'}
            if len(folders)!=1 or not m.filename.lower().endswith('.pdf') or m.file_size>20_000_000:
                raise ValueError('Expected only PDFs in 2025-FromAccount and 2025-ToAccount')
            role='input' if '2025-FromAccount' in folders else 'reference'
            blob=arc.read(m);key=hashlib.sha256(blob).hexdigest()
            if key in seen:raise ValueError('Duplicate source or cross-folder copy. Review before re-running.')
            rev=len(seen)+1
            def group(pair):
                prior=identities.setdefault(pair,[])
                result=prior.copy();prior.append(rev)
                return result
            seen[key]=dict(extract(blob,role,group=group),digest=key,revision=rev)
    return seen

def process(records,confirmed=False):
    # In this fixed MFJ1 exercise only, require both employee forms and both partnerships.
    amounts={}; comparisons={}; steps={}; reasons=[]
    ins=[d for d in records.values() if d['role']=='input']
    counts=Counter(d['form'] for d in ins)
    ok=lambda d: not d.get('correction') and not d.get('related')
    selection={k:'include' for k,d in records.items() if confirmed and ok(d) and d['role']=='input'}
    check=preview('mfj1',records,selection)
    reasons+=check['tasks']
    for row in check['checks']:
        key='1040 '+row['line'];line=row['line']
        form,n={'1a':('W-2',2),'25a':('W-2',2),'2b':('1099-INT',1),'3a':('1099-DIV',1),'3b':('1099-DIV',1)}[line]
        group=[d for d in ins if d['form']==form]
        valid=len(group)==len(row['inputs'])==n and all(map(ok,group)) and not(form=='W-2' and counts['W-2c'])
        amounts[key]=row['candidate_cents'] if valid else None
        comparisons[key]=row['expected_cents']
        steps[key]={'inputs':row['inputs'],'IRS':row['authority'],'box':[x['box'] for x in row['edges']]}
    analysis=check['analysis']
    reasons+=analysis.get('issues',[])
    for name,kind,n in [('Capital gains','FORM 1099-B',2),('Partnership income','SCHEDULE K-1',2)]:
        valid=counts[kind]==n and all(ok(d) for d in ins if d['form']==kind)
        if kind=='FORM 1099-B':valid=valid and counts['1099-DIV']==1 and all(ok(d) for d in ins if d['form']=='1099-DIV')
        for row in analysis.get('paths',{}).get(name,[]):
            k=row['key']
            if k not in RULES:continue
            amounts[k]=row['value'] if valid else None
            comparisons[k]=row.get('expected')
            steps[k]={'inputs':row['dependencies'],'IRS':row['authority']}
    for key in [*RULES,'Allowed rental','1040 9','1040 24']:
        amounts.setdefault(key,None)
    for k,src in [('B 4','1040 2b'),('B 6','1040 3b')]:
        amounts[k]=amounts[src]
        steps[k]={'inputs':steps[src]['inputs'],'IRS':'https://www.irs.gov/pub/irs-prior/f1040sb--2025.pdf'}
        vals=[obs['cents'] for d in records.values() if d['role']=='reference' and d['form']=='SCHEDULE B' for obs in d.get('observations',[]) if obs['label']==k]
        comparisons[k]=vals[0] if len(vals)==1 else None
    routes=['Form 1040']
    if (amounts['1040 3b'] or 0)>150000 or (amounts['1040 2b'] or 0)>150000:routes+=['Schedule B']
    if counts['FORM 1099-B']:routes+=['Form 8949 and Schedule D • review reporting exceptions']
    if counts['SCHEDULE K-1']:routes+=['Schedule E and Schedule 1 • check participation and loss limits','Form 8582 • check applicability']
    if counts['FORM 5498-SA']:routes+=['Form 8889 • check HSA activity']
    if any(counts[k] for k in ('FORM 1098','Contribution','Property tax','Medical')):routes+=['Schedule A • review itemization']
    reasons+=['Check unmapped forms, complete income, adjustments, deduction choice, tax, credits and payments independently.','No release or filing. Confirm basis, at-risk limits and allowed rental loss.']
    rows=[]
    for k,v in amounts.items():
        ref=comparisons.get(k)
        status='held' if v is None else 'no comparison' if ref is None else 'match' if v==ref else 'difference'
        rows.append(dict(field=k,candidate_cents=v,reference_cents=ref,status=status))
    return dict(year=2025,release=False,documents=len(records),sources=len(ins),review_routes=routes,rows=rows,trace=steps,dates=analysis.get('dates',[]),tasks=list(dict.fromkeys(reasons)),support_checks=check['support'],observations=[dict(document=d['revision'],form=d['form'],role=d['role'],fields=d.get('observations',[])) for d in records.values()])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path);parser.add_argument('out',type=Path)
    parser.add_argument('--verified-distinct',action='store_true',help='Use only after confirming the distinct current W-2s and K-1s and other source records.')
    a=parser.parse_args();os.umask(0o077)
    report=process(load(a.archive),a.verified_distinct)
    a.out.mkdir(mode=0o700,parents=True,exist_ok=False)
    (a.out/'review.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    for key,fields in [('candidate',['field','candidate_cents']),('comparison',['field','candidate_cents','reference_cents','status'])]:
        with (a.out/(key+'.csv')).open('x',newline='',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(report['rows'])
    print('Review only. Monetary units are cents. Blank values are unresolved.',Counter(r['status'] for r in report['rows']))
if __name__=='__main__':main()
