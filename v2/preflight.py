"""Report review blockers from source documents without opening reference returns."""
import argparse,json
from collections import Counter
from pathlib import Path
from mfj_adapter import extract,normalize,payroll_facts,rental_facts
from review_manifest import validate_binding

FLAGS=('scope_confirmed','qualified_dividend_worksheet_eligible','payroll_scope_confirmed',
       'niit_scope_confirmed','rental_scope_confirmed','qbi_scope_confirmed',
       'deduction_scope_confirmed')

def inspect(archive,review=None,distinct=False):
 review=review or {}
 template=json.loads(Path(__file__).with_name('extended-review-template.json').read_text())
 docs=extract(archive)
 blockers=[]
 try:validate_binding(review,docs)
 except (ValueError,TypeError,AttributeError) as e:blockers.append('Review binding held: '+str(e))
 if not distinct:blockers.append('Confirm distinct current source records and ownership')
 for key in FLAGS:
  if review.get(key) is not True:blockers.append('Review required: '+key)
 if not review.get('reviewer'):blockers.append('Document reviewer')
 if type(review.get('rental_is_qbi')) is not bool:blockers.append('Review rental QBI classification')
 count=review.get('standard_age_blind_count')
 if type(count) is not int or not 0<=count<=4:blockers.append('Review age and blindness count')
 for key,shape in template.items():
  if isinstance(shape,dict) and 'dollars' in shape:
   value=review.get(key,{})
   if (not isinstance(value,dict) or type(value.get('dollars')) is not int
       or value['dollars']<0 or not value.get('evidence')):
    blockers.append('Missing documented amount: '+key)
 for name,fn in [('Source normalization',lambda:normalize(docs,distinct)),
                 ('Payroll',lambda:payroll_facts(docs,review.get('payroll_scope_confirmed') is True)),
                 ('Rental',lambda:rental_facts(docs))]:
  try:fn()
  except (ValueError,TypeError,KeyError) as e:blockers.append(name+' held: '+str(e))
 return {'status':'review required' if blockers else 'preflight passed',
         'source_document_types':dict(Counter(d['form'] for d in docs)),
         'blockers':blockers,'filing_ready':False,
         'note':'Preflight checks assertions and structure only. It does not verify tax eligibility.'}

def main():
 p=argparse.ArgumentParser()
 p.add_argument('archive');p.add_argument('--review');p.add_argument('--confirm-distinct',action='store_true')
 a=p.parse_args()
 try:
  review=json.loads(Path(a.review).read_text()) if a.review else {}
  print(json.dumps(inspect(a.archive,review,a.confirm_distinct),indent=2))
 except (ValueError,KeyError,OSError) as e:p.exit(1,'Preflight held: '+str(e)+'\n')
if __name__=='__main__':main()
