"""Run the restricted extended draft locally. Never reads reference documents."""
import argparse,json,os
from pathlib import Path
from mfj_adapter import extract,normalize,payroll_facts,rental_facts,evidence_index
from extended_draft import generate_extended
from review_manifest import validate_binding,source_manifest

def main():
 p=argparse.ArgumentParser()
 p.add_argument('archive');p.add_argument('review');p.add_argument('output')
 p.add_argument('--confirm-distinct',action='store_true')
 a=p.parse_args()
 try:
  docs=extract(a.archive)
  review=json.loads(Path(a.review).read_text())
  validate_binding(review,docs)
  facts=normalize(docs,a.confirm_distinct)
  payroll=payroll_facts(docs,review.get('payroll_scope_confirmed') is True)
  result=generate_extended(facts,payroll,review,rental_facts(docs))
  result['input_evidence']=evidence_index(docs)
  result['source_manifest']=source_manifest(docs)
  fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  with os.fdopen(fd,'w') as f:json.dump(result,f,indent=2)
  print('Private draft written.')
 except (ValueError,KeyError,OSError) as e:p.exit(1,'Draft held: '+str(e)+'\n')
if __name__=='__main__':main()
