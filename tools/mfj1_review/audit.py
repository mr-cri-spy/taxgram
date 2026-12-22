"""2025 MFJ1 review. All new arithmetic uses whole-dollar rounding."""
import sys, os, json
from pathlib import Path
from collections import Counter
from run import process, load

def rate(n,numerator,denominator=1000):
    return (n*numerator+denominator//2)//denominator

def payroll(wages,base,medicare):
    net=rate(base,9235,10000)
    if net<400: raise ValueError("Below scope")
    se=rate(min(net,max(176100-wages,0)),124)+rate(net,29)
    extra=rate(max(medicare-250000,0),9)+rate(max(0,net-max(250000-medicare,0)),9)
    return {'SE 12':se,'SE 13':rate(se,1,2),'8959 line 18':extra}

def candidates(src):
    records=list(src.values())
    if any(d["role"]!="input" for d in records):raise ValueError("Only source documents permitted")
    def group(k):return [x for x in records if x['form']==k]
    ws,ks=group('W-2'),group('SCHEDULE K-1')
    valid=lambda ds:len(ds)==2 and all(d['identity_known'] and not d['related'] and not d['correction'] for d in ds)
    preliminary=process(src,False)
    out={x['field']:x['candidate_cents'] for x in preliminary['rows']}
    # Separate provisional calculation from human acceptance of the records.
    if valid(ws) and not group('W-2c'):
        for line in ['1a','25a']:
            if all(line in w['facts'] for w in ws):
                out['1040 '+line]=sum(w['facts'][line]['cents'] for w in ws)
    if valid(ks):
        from taxgram.return_paths import analyze
        for row in analyze([dict(k,decision='include') for k in ks])['paths']['Partnership income']:
            if row['key'] in out:out[row['key']]=row['value']
    for name,label,n in [('A 11','Gift',2),('A 8a','Mortgage interest',1),('A 5b','Property payment',1)]:
        items=[o.get('cents') for d in records for o in d['observations'] if o['label']==label]
        out[name]=sum(items) if len(items)==n and None not in items else None
    for key in ['SE 12','SE 13','8959 line 18']:out[key]=None
    if valid(ws) and valid(ks) and not group('W-2c'):
        def owner(d):return min([d['revision']]+d['payroll']['prior_owner'])
        active=[k for k in ks if k['payroll'].get('se')]
        passive=[k for k in ks if k['path'].get('2',0)<0 and k["path"].get("1")==0 and k["path"].get("4c")==0 and not k["payroll"].get("se")]
        if len(active)==len(passive)==1 and active[0]!=passive[0] and len({owner(w) for w in ws})==2:
            matches=[w for w in ws if owner(w)==owner(active[0])]
            if matches:
                args=[matches[0]['payroll']['ss'],active[0]['payroll']['se']]+[w['payroll']['med'] for w in ws]
                if all(a is not None and a%100==0 for a in args) and args[1]>=50000:
                    out.update({k:v*100 for k,v in payroll(args[0]//100,args[1]//100,sum(args[2:])//100).items()})
    return out

def audit(records):
    src={k:d for k,d in records.items() if d['role']=='input'}
    frozen=candidates(src)
    full=process(records)
    refs=[d for d in records.values() if d['role']=='reference']
    values={}
    for d in refs:
        for k,v in d['facts'].items():values.setdefault('1040 '+k,[]).append(v['cents'])
        for item in d['observations']:values.setdefault(item['label'],[]).append(item['cents'])
        for k,v in d['path'].get('reference',{}).items():
            if not k.startswith('1040 '):values.setdefault(k,[]).append(v)
    ref={k:v[0] for k,v in values.items() if len(v)==1}
    def compare(data):
        return [{'field':k,'candidate':v,'target':ref.get(k),'status':'held' if v is None else 'unpaired' if ref.get(k) is None else 'match' if v==ref[k] else 'difference'} for k,v in data.items()]
    # Comparison-side consistency only. No reference data enters candidates.
    arithmetic={}
    def check(key,fn,*args):
        arithmetic[key]=fn(*(ref[x] for x in args)) if all(ref.get(x)!=None for x in args) else None
    add=lambda *xs:sum(xs)
    minus=lambda x,y:x-y
    floor=lambda x,y:max(0,x-y)
    check('1040 10',add,'8889 line 13','SE 13')
    check('1040 11a',minus,'1040 9','1040 10')
    check('1040 14',add,'1040 12e','1040 13a')
    check('1040 15',floor,'1040 11a','1040 14')
    check('1040 22',floor,'1040 18','1040 21')
    check('Schedule 2 line 21',add,'SE 12','8959 line 18','8960 line 17')
    check('1040 23',add,'Schedule 2 line 21')
    check('1040 24',add,'1040 22','1040 23')
    check('1040 37',floor,'1040 24','1040 33')
    check('Voucher amount',add,'1040 37')
    return dict(release=False,source_checks=compare(frozen),reference_only=compare(arithmetic),dates=full['dates'],review=full)
if __name__=='__main__':
    os.umask(0o077)
    result=audit(load(sys.argv[1]))
    with Path(sys.argv[2]).open('x') as f:json.dump(result,f,indent=2)
    for key in ('source_checks','reference_only'):
        print(key,Counter(r['status'] for r in result[key]))
        for r in result[key]:
            if r['status']!='match':print(r['field'],r['status'])
    print('Date differences',sum(r['source']!=r['reference'] for r in result['dates']))
