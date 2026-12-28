"""Reviewer-assisted draft for the restricted MFJ1 path. Never accepts a reference return."""
from engine import Engine,knowledge
from tax_worksheet import worksheet

REQUIRED=('allowed_rental_loss','adjustments','itemized_or_standard','qbi','additional_deduction',
          'schedule2_line3','credits_line19','schedule3_line8','other_taxes_line23')

def generate(facts, review, *, engine_factory=Engine):
 if review.get('scope_confirmed') is not True or not review.get('reviewer'):
  raise ValueError('Document scope and reviewer before generating a draft')
 if review.get('qualified_dividend_worksheet_eligible') is not True:
  raise ValueError('Verify applicable tax worksheet and special gain exclusions')
 amounts={}
 for k in REQUIRED:
  x=review.get(k,{})
  if type(x.get('dollars')) is not int or x['dollars']<0 or not x.get('evidence'):
   raise ValueError('Missing reviewed decision: '+k)
  amounts[k]=x['dollars']*100
 ceiling=review.get('verified_rental_loss_ceiling_dollars')
 if type(ceiling) is not int or amounts['allowed_rental_loss']>ceiling*100:
  raise ValueError('Verify rental loss ceiling')
 if facts['1040 3a']>facts['1040 3b']:raise ValueError('Invalid qualified dividends')
 e=engine_factory(knowledge())
 f=dict(facts)
 f.update({'Allowed rental':-amounts['allowed_rental_loss'],
           'Reviewed adjustments':amounts['adjustments'],
           'Reviewed deduction':amounts['itemized_or_standard'],
           'Reviewed QBI deduction':amounts['qbi'],
           'Reviewed additional deduction':amounts['additional_deduction'],
           'Reviewed Schedule 2 line 3':amounts['schedule2_line3'],
           'Reviewed credits line 19':amounts['credits_line19'],
           'Reviewed Schedule 3 line 8':amounts['schedule3_line8'],
           'Reviewed other taxes':amounts['other_taxes_line23']})
 final=e.run('1040 24',f)
 trace=final['trace']
 values={r['field']:r['cents'] for r in trace}
 from engine import node
 def value(k):
  n=str(node('1040 '+k))
  return values[n] if n in values else facts['1040 '+k]
 if value('7a')<0 or value('11a')<0:raise ValueError('Loss limitation outside scope')
 fields={k:value(k) for k in ('1a','2b','3a','3b','7a','8','9','10','11a','12e',
       '13a','13b','14','15','16','17','18','19','20','21','22','23','24')}
 gain=e.run('QBI net gain',facts)['cents']
 w=worksheet(fields['15']//100,facts['1040 3a']//100,gain//100,eligible=True)
 return dict(status='reviewer-assisted draft',filing_ready=False,year=2025,
             fields_cents=fields,worksheet=w,trace=trace,decisions=review,
             required_forms=['1040','8949','Schedule D','Schedule E','Schedule 1'],
             form_selection='Restricted case path. Review all additional schedules and credits.')
