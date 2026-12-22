"""Source-only MFJ1 evidence reconciliation. Never opens reference returns."""
import argparse,json,os
from collections import Counter
from mfj_adapter import extract,normalize,payroll_facts,rental_facts,evidence_index
from engine import Engine,knowledge

def review_sources(archive):
 docs=extract(archive)
 engine=Engine(knowledge())
 report={'status':'provisional evidence review','filing_ready':False,
         'source_manifest':sorted(d['digest'] for d in docs),
         'document_types':dict(Counter(d['form'] for d in docs)),
         'input_evidence':evidence_index(docs),'calculations':{},
         'source_observations':[],'decisions':[]}
 for d in docs:
  for o in d.get('observations',[]):
   report['source_observations'].append(dict(document=d['revision'],**o))
 def calc(target,facts):
  result=engine.run(target,facts)
  report['calculations'][target]=result
  return result['cents']
 try:
  # Structural identity checks permit provisional arithmetic only. No human
  # confirmation, source completeness or eligibility is implied.
  facts=normalize(docs,provisional=True)
  for target in ('1040 7a','E 30'):
   calc(target,facts)
  payroll=payroll_facts(docs,provisional=True)
  for target in ('SE 12','SE 13','8959 18'):calc(target,payroll)
  rental=rental_facts(docs)['Rental reported loss']
  # These are bounds for the restricted current-year model, not a deduction.
  bounds={}
  for label,allowed in [('none_allowed',0),('entire_current_loss_allowed',rental)]:
   f=dict(facts,**{'Allowed rental':-allowed})
   bounds[label]={k:engine.run(k,f)['cents'] for k in ('1040 8','1040 9')}
  report['conditional_income_bounds_cents']=bounds
  report['decisions'].append({'topic':'Rental loss','status':'held',
   'reason':'K-1 capital accounts and liability allocations do not establish adjusted outside basis, at-risk amounts or passive deductibility.',
   'request':'Obtain partner basis rollforward, at-risk schedule, participation and rental classification, prior suspended losses and other passive income.',
   'authority':'https://www.irs.gov/instructions/i1065sk1'})
 except (ValueError,TypeError,KeyError) as e:
  report['decisions'].append({'topic':'Source calculation','status':'held','reason':str(e)})
 report['decisions'].extend([
  {'topic':'Source completeness','status':'review','request':'Confirm distinct current W-2s and K-1s, ownership, broker trade dates, corrections, carryovers and other income.'},
  {'topic':'HSA','status':'held','request':'Confirm coverage by month, contribution attribution and year, employer amounts, distributions and qualified expenses. Obtain Form 1099-SA if applicable.',
   'authority':'https://www.irs.gov/instructions/i8889'},
  {'topic':'Charity','status':'held','request':'Reconcile individual receipt with annual statement for overlap, substantiation and deductible amount.'},
  {'topic':'Medical','status':'held','request':'Reconcile receipts with EOBs and reimbursements. Establish amounts paid and exclude HSA-funded costs.'},
  {'topic':'Itemization','status':'review','request':'Verify mortgage eligibility and property tax payment period, other SALT and standard deduction eligibility.'},
  {'topic':'Credits and QBI','status':'held','request':'Confirm dependents, eligibility, QBI statements and allocable deductions, credit limitations and any additional taxes or deductions.'},
  {'topic':'Payments','status':'held','request':'Confirm all withholding, estimated payments and refundable credits. Reconcile any additional Medicare withholding.'}
 ])
 topics={'Rental loss':('SCHEDULE K-1',),'Source completeness':('W-2','SCHEDULE K-1','FORM 1099-B'),
         'HSA':('FORM 5498-SA','W-2'),'Charity':('Contribution',),'Medical':('Medical',),
         'Itemization':('FORM 1098','Property tax'),'Credits and QBI':('SCHEDULE K-1',),
         'Payments':('W-2',)}
 for decision in report['decisions']:
  decision['source_documents']=[d['revision'] for d in docs if d['form'] in topics.get(decision['topic'],())]
 return report

def main():
 p=argparse.ArgumentParser()
 p.add_argument('archive');p.add_argument('private_output')
 a=p.parse_args()
 try:
  result=review_sources(a.archive)
  fd=os.open(a.private_output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  with os.fdopen(fd,'w') as f:json.dump(result,f,indent=2)
  print('Private source-only evidence report written. Filing remains on hold.')
 except (ValueError,KeyError,OSError) as e:p.exit(1,'Review held: '+str(e)+'\n')
if __name__=='__main__':main()
