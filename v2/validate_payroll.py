"""Compare frozen source-only candidates with references after execution."""
import argparse,io,sys,zipfile,json
from pathlib import Path
from mfj_adapter import extract,payroll_facts,normalize
from engine import Engine,knowledge

def compare(archive,confirm_distinct,confirm_payroll):
 docs=extract(archive)
 normalize(docs,confirm_distinct)
 facts=payroll_facts(docs,confirm_payroll)
 engine=Engine(knowledge())
 # Freeze all candidates before opening the reference folder.
 candidates={k:engine.run(k,facts)['cents'] for k in ('SE 12','SE 13','8959 18')}
 with zipfile.ZipFile(archive) as z:
  buf=io.BytesIO()
  with zipfile.ZipFile(buf,'w') as out:
   for item in z.infolist():
    if not item.is_dir() and '2025-ToAccount' in item.filename.split('/')[:-1]:
     if item.file_size>20_000_000:raise ValueError('Oversized reference')
     out.writestr(item.filename,z.read(item))
 buf.seek(0)
 root=Path(__file__).resolve().parents[1]
 sys.path.insert(0,str(root/'runner' if (root/'runner').exists() else root/'tools/mfj1_review'))
 from run import load
 refs=load(buf)
 observed={}
 for d in refs.values():
  for o in d['observations']:
   key={'8959 line 18':'8959 18'}.get(o['label'],o['label'])
   if key in candidates:observed.setdefault(key,[]).append(o['cents'])
 return {k:('unpaired' if len(observed.get(k,[]))!=1 else
            'match' if v==observed[k][0] else 'difference') for k,v in candidates.items()}

if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('archive');p.add_argument('--confirm-distinct',action='store_true')
 p.add_argument('--confirm-payroll',action='store_true');a=p.parse_args()
 try:print(json.dumps(compare(a.archive,a.confirm_distinct,a.confirm_payroll),indent=2))
 except (ValueError,KeyError,OSError) as e:p.exit(1,'Comparison held: '+str(e)+'\n')
