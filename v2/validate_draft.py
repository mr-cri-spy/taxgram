"""Compare a previously frozen private draft with a separate reference return.
This module never imports or calls the calculation engine.
"""
import argparse,hashlib,io,json,os,zipfile,logging
from decimal import Decimal,InvalidOperation
from pathlib import Path
from pypdf import PdfReader

# 2025 IRS Form 1040 widget locations, checked against the official blank PDF.
SLOTS={
 '1a':'f1_47','2b':'f1_59','3a':'f1_60','3b':'f1_61',
 '7a':'f1_70','8':'f1_72','9':'f1_73','10':'f1_74','11a':'f1_75',
 '12e':'f2_02','13a':'f2_03','13b':'f2_04','14':'f2_05','15':'f2_06',
 '16':'f2_08','17':'f2_09','18':'f2_10','19':'f2_11','20':'f2_12',
 '21':'f2_13','22':'f2_14','23':'f2_15','24':'f2_16','25a':'f2_17',
 '25b':'f2_18','25c':'f2_19','25d':'f2_20','26':'f2_21','27a':'f2_23',
 '28':'f2_24','29':'f2_25','30':'f2_26','31':'f2_27','32':'f2_28',
 '33':'f2_29','34':'f2_30','37':'f2_35',
}

def cents(value):
 if value is None:return None
 text=str(value).strip().replace(',','')
 if not text:return None
 try:
  n=Decimal(text)*100
  return int(n) if n.is_finite() and n==n.to_integral_value() else None
 except (InvalidOperation,ValueError):return None

def compare_fields(candidate,widgets):
 for line,amount in candidate.items():
  if line not in SLOTS:raise ValueError('Unsupported candidate field '+line)
  if type(amount) is not int:raise ValueError('Invalid candidate amount')
 # Include populated mapped reference fields even when the draft omitted them.
 # A blank PDF widget is distinct from an explicit zero.
 populated={line for line,slot in SLOTS.items()
            if widgets.get(slot+'[0]') is not None and str(widgets[slot+'[0]']).strip()}
 rows={}
 for line in dict.fromkeys([*candidate,*[k for k in SLOTS if k in populated]]):
  raw=widgets.get(SLOTS[line]+'[0]')
  ref=cents(raw)
  if line not in candidate:status='missing_candidate'
  elif line not in populated:status='unpaired'
  elif ref is None:status='invalid_reference'
  else:status='match' if candidate[line]==ref else 'difference'
  rows[line]={'candidate_cents':candidate.get(line),'reference_cents':ref,'status':status}
 return rows

def coverage_summary(rows):
 """Describe mapped 1040 comparison coverage without claiming full-return validation."""
 from collections import Counter
 counts=dict(Counter(row['status'] for row in rows.values()))
 return {'mapped_1040_fields':len(SLOTS),'compared_or_flagged':len(rows),
         'status_counts':counts,
         'fields_requiring_review':[k for k,v in rows.items() if v['status']!='match'],
         'full_return_validated':False,
         'scope':'Mapped Form 1040 numeric fields only; schedules and nonnumeric fields require separate review.'}

def compare(draft,archive):
 logging.getLogger("pypdf").setLevel(logging.CRITICAL)
 if draft.get('year')!=2025 or draft.get('filing_ready') is not False:
  raise ValueError('Expected a 2025 review-only draft')
 manifest=draft.get('source_manifest')
 if not isinstance(manifest,list) or not manifest:raise ValueError('Missing source manifest')
 source_hashes=[];returns=[]
 with zipfile.ZipFile(archive) as z:
  entries=[i for i in z.infolist() if not i.is_dir()]
  if len(entries)>100 or sum(i.file_size for i in entries)>100_000_000:
   raise ValueError('Archive exceeds limits')
  for i in entries:
   if i.file_size>20_000_000:raise ValueError('Oversized document')
   folders=set(i.filename.split('/')[:-1])
   if '2025-FromAccount' in folders and '2025-ToAccount' not in folders:
    source_hashes.append(hashlib.sha256(z.read(i)).hexdigest())
   elif '2025-ToAccount' in folders and '2025-FromAccount' not in folders:
    blob=z.read(i);pdf=PdfReader(io.BytesIO(blob))
    text=pdf.pages[0].extract_text() if pdf.pages else ''
    if 'Individual Income Tax Return' in text and '1040' in text and '2025' in text and '1a' in text:
     returns.append(dict(pdf.get_form_text_fields() or {}))
   else:raise ValueError('Ambiguous document location')
 if sorted(source_hashes)!=sorted(manifest):raise ValueError('Source documents changed since draft')
 if len(returns)!=1:raise ValueError('Require exactly one reference Form 1040')
 return compare_fields(draft['fields_cents'],returns[0])

def main():
 p=argparse.ArgumentParser()
 p.add_argument('draft');p.add_argument('archive');p.add_argument('--private-report')
 a=p.parse_args()
 try:
  rows=compare(json.loads(Path(a.draft).read_text()),a.archive)
  if a.private_report:
   fd=os.open(a.private_report,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
   with os.fdopen(fd,'w') as f:json.dump(rows,f,indent=2)
  print(json.dumps({'fields':{k:v['status'] for k,v in rows.items()},
                    'coverage':coverage_summary(rows)},indent=2))
 except (ValueError,KeyError,OSError,zipfile.BadZipFile) as e:p.exit(1,'Comparison held: '+str(e)+'\n')
if __name__=='__main__':main()
