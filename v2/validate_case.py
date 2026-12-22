"""Offline comparison. Execute source-only first; reference parsing happens afterward."""
import sys,json
from pathlib import Path
from mfj_adapter import extract,normalize
from engine import Engine,knowledge
archive=sys.argv[1]
docs=extract(archive)
facts=normalize(docs,distinct_confirmed='--confirm-distinct' in sys.argv)
engine=Engine(knowledge())
candidate=engine.run('1040 7a',facts)
try:engine.run('1040 9',facts);hold=None
except ValueError as e:hold=str(e)
# Only now open reference records. Never pass them to Engine.
import io,zipfile
from run import load
with zipfile.ZipFile(archive) as z:
 refs=io.BytesIO()
 with zipfile.ZipFile(refs,'w') as out:
  for item in z.infolist():
   if not item.is_dir() and '2025-ToAccount' in item.filename.split('/')[:-1]:
    out.writestr(item.filename,z.read(item))
 refs.seek(0)
 records=load(refs)
expected=[r['facts']['7a']['cents'] for r in records.values() if r['form']=='1040' and '7a' in r['facts']]
print(json.dumps({'field':'1040 7a','candidate_cents':candidate['cents'],
 'reference_count':len(expected),'match':len(expected)==1 and candidate['cents']==expected[0],
 'total_income':'held' if hold else 'calculated','reason':hold,
 'review_required':True},indent=2))
