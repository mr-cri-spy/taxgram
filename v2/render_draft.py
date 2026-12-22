"""Render a private draft JSON as a self-contained, review-only HTML report."""
import argparse,json,os
from html import escape
from pathlib import Path

def render(data):
 def esc(x):return escape(str(x),quote=True)
 def money(v):return f'${v/100:,.2f}' if v>=0 else f'(${-v/100:,.2f})'
 def table(items):
  return '<table><tr><th>Field</th><th>Amount</th></tr>'+''.join(
   '<tr><td>'+esc(k)+'</td><td>'+money(v)+'</td></tr>' for k,v in items.items())+'</table>'
 sections={'Form 1040':data['fields_cents']}
 grouped={}
 for k,v in data.get('calculated_fields_cents',{}).items():
  if k.startswith('1040 '):continue
  key=k.split(' ')[0]
  grouped.setdefault(key,{})[k]=v
 sections.update(grouped)
 body=''.join('<section><h2>'+esc(k)+'</h2>'+table(v)+'</section>' for k,v in sections.items())
 trace=''.join('<li><b>'+esc(r['field'].split('/')[-1])+'</b> · '+money(r['cents'])+
    ' · <a rel="noreferrer" href="'+esc(r['source'])+'">IRS source</a></li>' for r in data.get('trace',[]))
 return '''<!doctype html><html lang="en"><meta charset="utf-8"><title>TaxGram private draft</title>
 <style>body{font:16px system-ui;background:#edf3f5;color:#173341;max-width:900px;margin:30px auto;padding:15px}section,header,details{background:white;padding:20px;border-radius:12px;margin:12px 0}header{background:#123441;color:white}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:7px;border-bottom:1px solid #d7e5e8}td:last-child{text-align:right}a{color:#006d63}</style>
 <header><h1>TaxGram · 2025 MFJ draft</h1><p>Private review only. Candidate values require independent verification. This is not a filing-ready return.</p></header>'''+body+'<details><summary>Calculation trace and IRS sources</summary><ol>'+trace+'</ol></details></html>'

def main():
 p=argparse.ArgumentParser();p.add_argument('draft');p.add_argument('output');a=p.parse_args()
 data=json.loads(Path(a.draft).read_text());html=render(data)
 fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as f:f.write(html)
 print('Private review report written.')
if __name__=='__main__':main()
