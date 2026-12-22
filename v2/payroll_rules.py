"""Restricted 2025 MFJ Schedule SE, Form 8959 and Form 8960 arithmetic.
All inputs and outputs are integer cents. Form amounts use whole dollars.
"""
from decimal import Decimal, ROUND_HALF_UP

def dollars_rate(cents, rate):
 return int((Decimal(cents)*Decimal(rate)/100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))*100

def whole(cents):
 return int((Decimal(cents)/100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))*100

# Each rule has a destination, operation, ordered operands and IRS source.
# Constants are 2025-specific and never applied to another tax year.
EXTRA = {
 'MFJ Medicare threshold': ('med_cap',[],'f8959',1),
 'MFJ NIIT threshold': ('niit_cap',[],'f8960',1),
 'SE 4a': ('se_net',['SE eligible earnings'],'f1040sse',1),
 'SE 6': ('sum',['SE 4a'],'f1040sse',1),
 'SE 7': ('ss_cap',[],'f1040sse',1),
 'SE 8a': ('sum',['Active spouse SS wages'],'f1040sse',1),
 'SE 9': ('subtract_floor',['SE 7','SE 8a'],'f1040sse',1),
 'SE 10': ('ss_tax',['SE 6','SE 9'],'f1040sse',1),
 'SE 11': ('med_tax',['SE 6'],'f1040sse',1),
 'SE 12': ('sum',['SE 10','SE 11'],'f1040sse',1),
 'SE 13': ('half',['SE 12'],'f1040sse',1),
 '8959 6': ('subtract_floor',['Medicare wages','MFJ Medicare threshold'],'f8959',1),
 '8959 7': ('extra_med',['8959 6'],'f8959',1),
 '8959 11': ('subtract_floor',['MFJ Medicare threshold','Medicare wages'],'f8959',1),
 '8959 12': ('subtract_floor',['SE 6','8959 11'],'f8959',1),
 '8959 13': ('extra_med',['8959 12'],'f8959',1),
 '8959 18': ('sum',['8959 7','8959 13'],'f8959',1),
 '8960 15': ('subtract_floor',['8960 13','MFJ NIIT threshold'],'f8960',1),
 '8960 16': ('minimum',['8960 12','8960 15'],'f8960',1),
 '8960 17': ('niit',['8960 16'],'f8960',1),
}

def operate(op,values):
 if op=='sum':return sum(values)
 if op=='tax_mfj':
  from tax_worksheet import worksheet
  if any(v<0 or v%100 for v in values):raise ValueError('Whole-dollar tax worksheet inputs required')
  return worksheet(*(v//100 for v in values),eligible=True)['tax']*100
 if op=='difference':return values[0]-values[1]
 if op=='positive':return max(0,values[0])
 if op=='twenty':return dollars_rate(values[0],'.20')
 if op=='qbi_threshold':
  if values[0]>39460000 or values[0]<0:raise ValueError('Form 8995-A or other method required')
  return values[0]
 if op=='ss_cap':return 17610000
 if op in ('med_cap','niit_cap'):return 25000000
 if op=='subtract_floor':return max(0,values[0]-values[1])
 if op=='minimum':return min(values)
 if op=='maximum':return max(values)
 if op=='standard_base':return 3150000
 if op=='standard_add':
  if values[0] not in (0,100,200,300,400):raise ValueError('Invalid age/blind count')
  return values[0]*1600
 if op=='medical_floor':return dollars_rate(values[0],'.075')
 if op=='salt_cap':
  reduction=dollars_rate(max(0,values[0]-50000000),'.30')
  return max(1000000,4000000-reduction)
 if op=='nonnegative_minimum':return max(0,min(values))
 if op=='se_net':
  n=dollars_rate(values[0],'.9235')
  if n<40000:raise ValueError('SE below minimum or special method outside scope')
  return n
 if op=='ss_tax':return dollars_rate(min(values),'.124')
 if op=='med_tax':return dollars_rate(values[0],'.029')
 if op=='half':return dollars_rate(values[0],'.5')
 if op=='extra_med':return dollars_rate(values[0],'.009')
 if op=='niit':return dollars_rate(values[0],'.038')
 raise ValueError('Unsupported operation: '+op)
