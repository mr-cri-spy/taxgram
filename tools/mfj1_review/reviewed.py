"""Optional reviewer-supplied decisions. Never reads comparison amounts."""
import json,sys,os
from pathlib import Path
from audit import load,candidates
keys=['allowed_rental_loss','other_adjustments','deduction_line12e','qbi_line13a','additional_line13b','tax_line16','schedule2_line3','credits_line19','schedule3_line8','other_taxes_line23']
def calculate(src,decisions):
    if not decisions.get('reviewer') or decisions.get('scope_verified') is not True:
        raise ValueError('Require documented review of the fixed case scope')
    for k in keys:
        x=decisions[k]
        if not x['evidence'].strip() or type(x['cents']) is not int or x['cents']<0:
            raise ValueError('Missing amount or evidence for '+k)
    a={k:decisions[k]['cents'] for k in keys}
    rental=sum(-d['path']['2'] for d in src.values() if d['form']=='SCHEDULE K-1' and d['path']['2']<0)
    if a['allowed_rental_loss']>rental:raise ValueError('Loss exceeds case scope')
    v=candidates(src)
    if any(v.get(k) is None for k in ('E 30','1040 1a','1040 2b','1040 3b','1040 7a','SE 13')):
        raise ValueError('Missing required source facts')
    v['Allowed rental']=-a['allowed_rental_loss']
    for k in ('E 32','E 41','Sch 1 5','Sch 1 10','1040 8'):v[k]=v['E 30']+v['Allowed rental']
    v['1040 9']=sum(v['1040 '+k] for k in ['1a','2b','3b','7a','8'])
    v['1040 10']=v['SE 13']+a['other_adjustments']
    v['1040 11a']=v['1040 9']-v['1040 10']
    v['1040 14']=a['deduction_line12e']+a['qbi_line13a']+a['additional_line13b']
    v['1040 15']=max(0,v['1040 11a']-v['1040 14'])
    if decisions.get('reviewed_taxable_income_cents')!=v['1040 15']:raise ValueError('Recheck the tax worksheet against line 15')
    v['1040 18']=a['tax_line16']+a['schedule2_line3']
    v['1040 21']=a['credits_line19']+a['schedule3_line8']
    v['1040 22']=max(0,v['1040 18']-v['1040 21'])
    v['1040 24']=v['1040 22']+a['other_taxes_line23']
    return dict(release=False,mode='Reviewer-assisted scenario only',cents=v)
if __name__=='__main__':
    os.umask(0o077)
    src={k:d for k,d in load(sys.argv[1]).items() if d['role']=='input'}
    result=calculate(src,json.loads(Path(sys.argv[2]).read_text()))
    with Path(sys.argv[3]).open('x') as f:json.dump(result,f,indent=2)
