"""Offline candidate extraction. Original documents remain local. No reference values enter execution."""
import sys, io, zipfile, json, logging
from pathlib import Path
from engine import Engine, knowledge

def source_archive(archive):
 """Build a bounded source-only archive without reading reference PDF contents."""
 from pathlib import PurePosixPath
 buf=io.BytesIO()
 with zipfile.ZipFile(archive) as src:
  entries=[e for e in src.infolist() if not e.is_dir()]
  if not entries or len(entries)>100 or sum(e.file_size for e in entries)>100_000_000:
   raise ValueError('Invalid document count or archive size')
  selected=[];names=set()
  for e in entries:
   path=PurePosixPath(e.filename)
   if ('\\' in e.filename or path.is_absolute() or '..' in path.parts
       or e.filename.casefold() in names or path.suffix.lower()!='.pdf'
       or e.file_size>20_000_000):
    raise ValueError('Invalid archive member')
   names.add(e.filename.casefold())
   roles=set(path.parts[:-1]) & {'2025-FromAccount','2025-ToAccount'}
   if len(roles)!=1:raise ValueError('Ambiguous document role')
   if '2025-FromAccount' in roles:selected.append(e)
  if not selected:raise ValueError('No source documents')
  with zipfile.ZipFile(buf,'w') as out:
   for e in selected:out.writestr(e.filename,src.read(e))
 buf.seek(0)
 return buf

def extract(archive):
 # PDF warnings can contain document metadata. Keep private parser logs quiet.
 logging.getLogger("pypdf").setLevel(logging.CRITICAL)
 # Only source files are passed to the existing parser.
 root=Path(__file__).resolve().parents[1]
 sys.path.insert(0,str(root/'runner' if (root/'runner').exists() else root/'tools/mfj1_review'))
 from run import load
 return list(load(source_archive(archive)).values())

def normalize(docs, distinct_confirmed=False, *, provisional=False):
 if any(d['role']!='input' for d in docs):raise ValueError('Reference documents forbidden')
 if not distinct_confirmed and not provisional:raise ValueError('Confirm distinct current documents and ownership first')
 if provisional:
  for form in ('W-2','SCHEDULE K-1'):
   group_docs=[d for d in docs if d['form']==form]
   if len(group_docs)!=2 or not all(d.get('identity_known') for d in group_docs):
    raise ValueError('Ambiguous source identity: '+form)
  if len({d['digest'] for d in docs})!=len(docs):raise ValueError('Duplicate source documents')
 if any(d.get('correction') or d.get('related') for d in docs):raise ValueError('Resolve corrected or overlapping records')
 def group(kind):return [d for d in docs if d['form']==kind]
 def total(kind,line,n):
  ds=group(kind)
  if len(ds)!=n or any(line not in d['facts'] for d in ds):raise ValueError('Incomplete '+kind)
  return sum(d['facts'][line]['cents'] for d in ds)
 facts={'1040 1a':total('W-2','1a',2),'1040 25a':total('W-2','25a',2),'1040 2b':total('1099-INT','2b',1),
        '1040 3a':total('1099-DIV','3a',1),'1040 3b':total('1099-DIV','3b',1)}
 div=group('1099-DIV')[0]['path'].get('DIV 2a')
 if div is None:raise ValueError('Missing dividend distribution')
 facts['DIV 2a']=div
 for code in 'AD':
  ds=[d for d in group('FORM 1099-B') if d['path'].get('code')==code]
  if len(ds)!=1 or not ds[0]['path'].get('supported'):raise ValueError('Unsupported trade')
  p=ds[0]['path']
  facts[code+' proceeds']=p['proceeds'];facts[code+' negative basis']=-p['basis']
 ks=group('SCHEDULE K-1')
 if len(ks)!=2 or any(k['path'].get('1') is None or k['path'].get('4c') is None for k in ks):raise ValueError('Incomplete K-1')
 facts['K1 ordinary']=sum(k['path']['1'] for k in ks)
 facts['K1 guaranteed']=sum(k['path']['4c'] for k in ks)
 # Allowed rental is deliberately absent until basis, at-risk and passive rules are reviewed.
 return facts

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('--confirm-distinct',action='store_true');a=p.parse_args()
 docs=extract(a.archive)
 try:
  facts=normalize(docs,a.confirm_distinct)
  result=Engine(knowledge()).run('1040 7a',facts)
  try:Engine(knowledge()).run('1040 9',facts)
  except ValueError as e:result['total_income_hold']=str(e)
  print(json.dumps(result,indent=2))
 except ValueError as e:print(json.dumps({'status':'held','reason':str(e)}))

def payroll_facts(docs, confirmed=False, *, provisional=False):
 # Ownership matching is provisional until a reviewer verifies the records.
 if not confirmed and not provisional:raise ValueError('Confirm payroll scope and ownership')
 if any(d['role']!='input' for d in docs):raise ValueError('Reference documents forbidden')
 ws=[d for d in docs if d['form']=='W-2']
 ks=[d for d in docs if d['form']=='SCHEDULE K-1']
 if len(ws)!=2 or len(ks)!=2 or any(not d.get('identity_known') or d.get('correction') or d.get('related') for d in ws+ks):
  raise ValueError('Unresolved payroll documents')
 def owner(d):return min([d['revision']]+d['payroll'].get('prior_owner',[]))
 if len({owner(w) for w in ws})!=2:raise ValueError('Ambiguous wage ownership')
 active=[k for k in ks if k['payroll'].get('se') is not None and k['payroll']['se']>0]
 if len(active)!=1:raise ValueError('Only one active SE partner supported')
 matches=[w for w in ws if owner(w)==owner(active[0])]
 if len(matches)!=1:raise ValueError('Cannot match active partner to wages')
 ss=matches[0]['payroll'].get('ss');med=[w['payroll'].get('med') for w in ws]
 se=active[0]['payroll']['se']
 if any(v is None or v<0 or v%100 for v in [ss,se]+med):
  raise ValueError('Missing or fractional payroll amounts outside scope')
 return {'Active spouse SS wages':ss,'Medicare wages':sum(med),'SE eligible earnings':se}

def rental_facts(docs):
 if any(d['role']!='input' for d in docs):raise ValueError('Reference documents forbidden')
 ks=[d for d in docs if d['form']=='SCHEDULE K-1']
 if len(ks)!=2:raise ValueError('Unsupported partnership count')
 losses=[d['path'].get('2') for d in ks]
 if any(v is None or v>0 or v%100 for v in losses) or sum(v<0 for v in losses)!=1:
  raise ValueError('Exactly one current rental loss required')
 return {'Rental reported loss':-sum(losses)}

def evidence_index(docs):
 """Private source locators for normalized facts. No taxpayer identifiers."""
 if any(d['role']!='input' for d in docs):raise ValueError('Reference documents forbidden')
 mapping={'W-2':['1040 1a','1040 25a','Active spouse SS wages','Medicare wages'],
          '1099-INT':['1040 2b'],'1099-DIV':['1040 3a','1040 3b','DIV 2a'],
          'SCHEDULE K-1':['K1 ordinary','K1 guaranteed','SE eligible earnings','Rental reported loss']}
 result={}
 for d in docs:
  concepts=mapping.get(d['form'],[])
  if d['form']=='FORM 1099-B':
   code=d['path'].get('code')
   concepts=[code+' proceeds',code+' negative basis'] if code in ('A','D') else []
  for concept in concepts:
   result.setdefault(concept,[]).append({'document':d['revision'],'form':d['form'],
                                       'sha256':d['digest']})
 return result
