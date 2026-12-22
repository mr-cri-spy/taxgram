"""2025 MFJ line 16. Restricted IRS Qualified Dividends and Capital Gain Tax Worksheet.
Whole dollars. Caller must establish worksheet eligibility and absence of special methods.
"""
import csv,bisect
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
TABLE=list(csv.DictReader(Path(__file__).with_name('mfj2025_tax_table.csv').open()))
LOW=[int(r['lower']) for r in TABLE]
SOURCE='https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf'
def rounded(n):return int(Decimal(n).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
def ordinary(income):
 if type(income) is not int or income<0:raise ValueError('Nonnegative whole dollars required')
 if income<100000:
  row=TABLE[bisect.bisect_right(LOW,income)-1]
  if income>=int(row['upper']):raise ValueError('Tax table gap')
  return int(row['tax'])
 for ceiling,rate,subtract in [(206700,22,'10172'),(394600,24,'14306'),(501050,32,'45874'),(751600,35,'60905.50'),(10**12,37,'75937.50')]:
  if income<=ceiling:return rounded(Decimal(income)*Decimal(rate)/100-Decimal(subtract))
 raise ValueError('Outside scope')
def worksheet(taxable,qualified,net_gain,*,eligible=False):
 if not eligible:raise ValueError('Confirm worksheet eligibility and no special tax methods')
 if any(type(x) is not int or x<0 for x in (taxable,qualified,net_gain)):raise ValueError('Nonnegative whole dollars required')
 preferred=qualified+net_gain
 base=max(0,taxable-preferred)
 zero=max(0,min(taxable,96700)-min(base,min(taxable,96700)))
 fifteen=min(max(0,min(taxable,preferred)-zero),max(0,min(taxable,600050)-(base+zero)))
 twenty=max(0,min(taxable,preferred)-zero-fifteen)
 regular=ordinary(base)
 result=min(rounded(Decimal(regular)+Decimal(fifteen)*Decimal('.15')+Decimal(twenty)*Decimal('.20')),ordinary(taxable))
 return dict(tax=result,ordinary_base=base,zero=zero,fifteen=fifteen,twenty=twenty,
             ordinary_tax=regular,source=SOURCE+'#page=38',state='candidate')
