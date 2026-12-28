"""Restricted source-driven payroll and reviewed investment-income draft."""
from engine import Engine, knowledge
from draft import generate

def generate_extended(facts, payroll, review, rental, *, engine_factory=Engine):
 if review.get('payroll_scope_confirmed') is not True:
  raise ValueError('Verify payroll ownership and Schedule SE scope')
 if review.get('rental_scope_confirmed') is not True:
  raise ValueError('Verify single activity, basis, at-risk, passive classification, no carryovers or special allowance and excess loss limits')
 if review.get('deduction_scope_confirmed') is not True:
  raise ValueError('Verify standard deduction eligibility, Schedule A amounts and SALT MAGI scope')
 if review.get('qbi_scope_confirmed') is not True or type(review.get('rental_is_qbi')) is not bool:
  raise ValueError('Verify Form 8995 eligibility, QBI classification and no carryovers')
 if review.get('niit_scope_confirmed') is not True:
  raise ValueError('Verify Form 8960 scope and MAGI adjustments')
 def amount(k):
  v=review.get(k,{})
  if type(v.get('dollars')) is not int or v['dollars']<0 or not v.get('evidence'):
   raise ValueError('Missing reviewed decision: '+k)
  return v['dollars']*100
 e=engine_factory(knowledge());extra=[]
 def calc(k,fs):
  r=e.run(k,fs);extra.extend(r['trace']);return r['cents']
 se=calc('SE 12',payroll);half=calc('SE 13',payroll)
 med=calc('8959 18',payroll)
 # Only cases where MAGI equals AGI are supported.
 rental_inputs=dict(rental,**{'Reviewed basis capacity':amount('basis_capacity'),
  'Reviewed at risk capacity':amount('at_risk_capacity'),'Reviewed passive income':amount('passive_income')})
 loss=calc('Rental allowed',rental_inputs)
 total=calc('1040 9',dict(facts,**{'Allowed rental':-loss}))
 agi=total-amount('other_adjustments')-half
 if agi<0:raise ValueError('Negative AGI outside scope')
 count=review.get('standard_age_blind_count')
 if type(count) is not int or not 0<=count<=4:raise ValueError('Verify age and blindness count')
 deduction_inputs={'AGI for deductions':agi,'Reviewed age blind count':count*100,
  'Reviewed medical expenses':amount('medical_expenses'),'Reviewed SALT paid':amount('salt_paid'),
  'Reviewed mortgage deduction':amount('mortgage_deduction'),
  'Reviewed charity deduction':amount('charity_deduction'),
  'Reviewed other itemized':amount('other_itemized')}
 deduction=calc('Deduction choice',deduction_inputs)
 before_qbi=max(0,agi-deduction-amount('additional_deduction'))
 if calc('D 16',facts)<0:raise ValueError('Capital loss limitation outside scope')
 qbi_se=amount('qbi_allocable_se_deduction')
 if qbi_se>half:raise ValueError('QBI SE allocation exceeds deduction')
 qbi_inputs=dict(facts)
 qbi_inputs.update(payroll)
 qbi_inputs.update({'Reviewed QBI other deductions':amount('qbi_other_allocable_deductions'),
                    'Reviewed QBI SE deduction':qbi_se,
                    'QBI eligible rental loss':loss if review['rental_is_qbi'] else 0,
                    'Taxable before QBI':before_qbi})
 qbi=calc('8995 15',qbi_inputs)
 niit=calc('8960 17',{'8960 12':amount('net_investment_income'),'8960 13':agi})
 adjusted=dict(review)
 adjusted['itemized_or_standard']={'dollars':deduction//100,'evidence':'Restricted standard and Schedule A comparison'}
 adjusted['qbi']={'dollars':qbi//100,'evidence':'Restricted Form 8995 graph with reviewed classifications'}
 adjusted['allowed_rental_loss']={'dollars':loss//100,'evidence':'Restricted loss limitation graph using reviewed capacities'} 
 adjusted['verified_rental_loss_ceiling_dollars']=rental['Rental reported loss']//100
 adjusted['adjustments']={'dollars':(amount('other_adjustments')+half)//100,'evidence':'Reviewed adjustments plus Schedule SE line 13'}
 adjusted['other_taxes_line23']={'dollars':(amount('other_taxes_excluding_se_medniit')+se+med+niit)//100,'evidence':'Reviewed other taxes plus SE, 8959 and 8960'}
 result=generate(facts,adjusted,engine_factory=engine_factory)
 withholding=facts.get('1040 25a')
 if type(withholding) is not int or withholding<0:raise ValueError('Missing W-2 withholding')
 payment_inputs={'1040 25a':withholding,
  'Reviewed 1099 withholding':amount('withholding_1099'),
  'Reviewed other withholding':amount('other_withholding'),
  'Reviewed estimated payments':amount('estimated_payments'),
  'Reviewed EIC':amount('eic'),'Reviewed ACTC':amount('actc'),
  'Reviewed education credit':amount('education_credit'),
  'Reviewed adoption credit':amount('adoption_credit'),
  'Reviewed Schedule 3 line 15':amount('schedule3_line15')}
 payments=calc('1040 33',payment_inputs)
 tax=result['fields_cents']['24']
 from urllib.parse import unquote
 payment_fields={}
 for step in extra:
  label=unquote(step['field'].split('/')[-1])
  if label.startswith('1040 '):payment_fields[label[5:]]=step['cents']
 result['fields_cents'].update(payment_fields)
 result['fields_cents'].update({'25a':withholding,'34':max(0,payments-tax),'37':max(0,tax-payments)})
 result['supporting_fields_cents']={'Rental allowed':loss,'Deduction choice':deduction,'8995 15':qbi,'SE 12':se,'SE 13':half,'8959 18':med,'8960 17':niit}
 result['trace']=extra+result['trace']
 from urllib.parse import unquote
 result['calculated_fields_cents']={unquote(r['field'].split('/')[-1]):r['cents'] for r in result['trace']}
 result['required_forms']+=['Schedule SE']
 if calc('A 17',deduction_inputs)>calc('Standard deduction',deduction_inputs):result['required_forms'].append('Schedule A')
 if qbi:result['required_forms'].append('8995')
 if med:result['required_forms'].append('8959')
 if niit:result['required_forms'].append('8960')
 result['form_selection']='Candidate forms only. Review remaining credits, payments, schedules and filing requirements.'
 return result
