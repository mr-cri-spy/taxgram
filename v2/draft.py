"""Reviewer-assisted draft for the restricted MFJ1 path. Never accepts a reference return."""
from engine import Engine,knowledge
from tax_worksheet import worksheet

REQUIRED=('allowed_rental_loss','adjustments','itemized_or_standard','qbi','additional_deduction',
          'schedule2_line3','credits_line19','schedule3_line8','other_taxes_line23')

def generate(facts, review):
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
 e=Engine(knowledge());trace=[]
 def calc(k,fs):
  r=e.run(k,fs);trace.extend(r['trace']);return r['cents']
 def dollars(v):
  if v%100:raise ValueError('Whole-dollar inputs required')
  return v//100
 gain=calc('1040 7a',facts)
 d16=calc('D 16',facts);d15=calc('D 15',facts)
 e30=calc('E 30',facts)
 loss=amounts['allowed_rental_loss']
 # The allowed amount is a separately documented tax judgment.
 if loss>review.get('verified_rental_loss_ceiling_dollars',-1)*100:
  raise ValueError('Verify rental loss ceiling')
 f=dict(facts,**{'Allowed rental':-loss})
 additional=calc('1040 8',f)
 # Derived fields cannot be injected into the engine.
 total=calc('1040 9',f)
 agi=total-amounts['adjustments']
 if agi<0:raise ValueError('Negative AGI outside scope')
 deductions=amounts['itemized_or_standard']+amounts['qbi']+amounts['additional_deduction']
 taxable=max(0,agi-deductions)
 # Qualified dividends must be a reviewed subset of ordinary dividends.
 if facts['1040 3a']>facts['1040 3b']:raise ValueError('Invalid qualified dividends')
 w=worksheet(dollars(taxable),dollars(facts['1040 3a']),
             dollars(max(0,min(d15,d16))),eligible=True)
 tax=w['tax']*100
 before=tax+amounts['schedule2_line3']
 credits=amounts['credits_line19']+amounts['schedule3_line8']
 after=max(0,before-credits)
 fields={'1a':facts['1040 1a'],'2b':facts['1040 2b'],'3a':facts['1040 3a'],
         '3b':facts['1040 3b'],'7a':gain,'8':additional,'9':total,
         '10':amounts['adjustments'],'11a':agi,'12e':amounts['itemized_or_standard'],
         '13a':amounts['qbi'],'13b':amounts['additional_deduction'],'14':deductions,
         '15':taxable,'16':tax,'17':amounts['schedule2_line3'],'18':before,
         '19':amounts['credits_line19'],'20':amounts['schedule3_line8'],'21':credits,
         '22':after,'23':amounts['other_taxes_line23'],'24':after+amounts['other_taxes_line23']}
 return dict(status='reviewer-assisted draft',filing_ready=False,year=2025,
             fields_cents=fields,worksheet=w,trace=trace,
             decisions=review,required_forms=['1040','8949','Schedule D','Schedule E','Schedule 1'],
             form_selection='Restricted case path. Review all additional schedules and credits.')
