"""Generate a private reviewer-assisted draft from source documents only."""
import argparse, json, os
from pathlib import Path
from mfj_adapter import extract, normalize, evidence_index
from draft import generate
from review_manifest import validate_binding, source_manifest

def main():
 p=argparse.ArgumentParser()
 p.add_argument('archive',help='Private source archive')
 p.add_argument('review',help='Private reviewed decisions JSON')
 p.add_argument('output',help='New private output file')
 p.add_argument('--confirm-distinct',action='store_true')
 a=p.parse_args()
 try:
  docs=extract(a.archive)
  review=json.loads(Path(a.review).read_text())
  validate_binding(review,docs)
  facts=normalize(docs,a.confirm_distinct)
  result=generate(facts,review)
  result['input_evidence']=evidence_index(docs)
  result['source_manifest']=source_manifest(docs)
  # Never overwrite an existing file. Restrict access from creation.
  fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  with os.fdopen(fd,'w') as f:json.dump(result,f,indent=2)
  print('Private reviewer-assisted draft written.')
 except (ValueError,KeyError,OSError) as e:
  p.exit(1,'Draft held: '+str(e)+'\\n')
if __name__=='__main__':main()
