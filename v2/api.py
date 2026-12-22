"""Synthetic-only local explorer. No customer data endpoints."""
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
from urllib.parse import unquote
from engine import knowledge, Engine, query, T, KG, RDF, RDFS, node, customer_graph

app=FastAPI(title='TaxGram V2 research')
root=Path(__file__).parent
d=knowledge()
g=d.graph(KG)
SYNTHETIC={'1040 1a':10000000,'1040 25a':500000,'1040 2b':100000,'1040 3a':50000,'1040 3b':60000,
 'DIV 2a':10000,'A proceeds':100000,'A negative basis':-80000,
 'D proceeds':200000,'D negative basis':-150000,'K1 ordinary':300000,
 'K1 guaranteed':100000,'Allowed rental':0}
TARGETS=('1040 9','1040 7a','1040 8','D 16','E 41')

@app.get('/health')
def health():return {'status':'research','year':2025}
@app.get('/')
def home():return FileResponse(root/'index.html')
@app.get('/d3.min.js')
def js():return FileResponse(root/'d3.min.js',media_type='application/javascript')
@app.get('/queries/{name}')
def queries(name:str):
 try:return [[str(x) for x in row] for row in query(d,name)]
 except ValueError:raise HTTPException(404,'Unknown query')

@app.get('/graph')
def graph(view:Literal['ontology','case','calculation','trace']='ontology',field:str='1040 9'):
 if field not in TARGETS:raise HTTPException(400,'Unsupported field')
 run=Engine(d).run(field,SYNTHETIC)
 edges=list(g.subject_objects(T.dependsOn))
 if view!='ontology':
  # Traverse the actual rule dependencies returned by the execution engine.
  if view=='case':
   runs=[Engine(d).run(t,SYNTHETIC) for t in TARGETS]
  else:runs=[run]
  selected={r['field'] for result in runs for r in result['trace']}
  pairs={(str(s),str(o)) for s,o in edges if str(s) in selected}
  edges=[(s,o) for s,o in edges if (str(s),str(o)) in pairs]
 nodes=set(s for s,o in edges)|set(o for s,o in edges)
 values={str(node(k)):v for k,v in SYNTHETIC.items()}
 if view!='ontology':
  for result in runs:
   values.update({r['field']:r['cents'] for r in result['trace']})
 result=[]
 for n in nodes:
  rule=next(g.subjects(T.output,n),None)
  item={'id':str(n),'label':str(g.value(n,RDFS.label) or unquote(str(n).split('/')[-1])),
        'kind':'calculation' if rule else 'input'}
  if view!='ontology' and str(n) in values:item['cents']=values[str(n)]
  result.append(item)
 links=[{'source':str(s),'target':str(o),'kind':'dependsOn'} for s,o in edges]
 if view in ('case','trace'):
  # Synthetic evidence is represented in an actual separate RDF case graph.
  case=customer_graph('demo', {k:{'cents':v,'source':'urn:taxgram:synthetic:'+str(i)}
                     for i,(k,v) in enumerate(SYNTHETIC.items())}).graph('urn:taxgram:case:demo')
  for fact,concept in case.subject_objects(T.concept):
   if concept not in nodes:continue
   result.append({'id':str(fact),'label':'Evidence · '+unquote(str(concept).split('/')[-1]),
                  'kind':'evidence','cents':int(case.value(fact,T.cents))})
   links.append({'source':str(concept),'target':str(fact),'kind':'hasEvidence'})
 if view=='trace':
  added=set()
  for step in run['trace']:
   rule=step['rule'];source=step['source']
   for ident,label,kind in [(rule,'Rule · '+unquote(rule.split('/')[-1]),'rule'),
                            (source,'IRS · '+source.split('/')[-1],'source')]:
    if ident not in added:
     result.append({'id':ident,'label':label,'kind':kind});added.add(ident)
   links.extend([{'source':step['field'],'target':rule,'kind':'calculatedBy'},
                 {'source':rule,'target':source,'kind':'supportedBy'}])
 return {'nodes':result,'links':links,'view':view,'field':field,
         'result_cents':run['cents'] if view!='ontology' else None,'synthetic':True}

@app.get('/rule')
def rule(field:str):
 r=next(g.subjects(T.output,node(field)),None)
 if not r:raise HTTPException(404,'Rule unavailable')
 return {'rule':str(r),'metadata':[[str(p),str(o)] for p,o in g.predicate_objects(r)]}

from explorer import Explorer
from lineage import traverse, explain_field
from decisions import review_prompts, relevant_decisions
explorer = Explorer(d, SYNTHETIC, TARGETS)

@app.get('/explore')
def explore(scope:Literal['knowledge','case','trace']='knowledge',field:str='1040 9'):
 try:return explorer.project(scope,field)
 except ValueError as exc:raise HTTPException(400,str(exc))

@app.get('/traverse')
def traverse_graph(start:str, direction:Literal['forward','backward','both']='backward',
                   scope:Literal['knowledge','case','trace']='case',field:str='1040 9'):
 try:
  projection=explorer.project(scope,field)
  result=traverse(projection,start,direction)
  result['decisions']=relevant_decisions(result['parents'],SYNTHETIC)
  return result
 except ValueError as exc:raise HTTPException(400,str(exc))

@app.get('/verify')
def verify_graph_field(identifier:str):
 # The public endpoint only executes the fixed synthetic case.
 try:
  result=explain_field(d,identifier,SYNTHETIC)
  projection=explorer.project('case')
  nodes={n['id']:n for n in projection['nodes']}
  used={i for step in result['steps'] for i in step['inputs']}
  evidence=[]
  for edge in projection['links']:
   if edge['kind']=='HAS_EVIDENCE' and edge['source'] in used:
    fact=nodes[edge['target']]
    sources=[e['target'] for e in projection['links']
             if e['kind']=='FROM_SOURCE' and e['source']==fact['id']]
    evidence.append({'concept':edge['source'],'fact':fact['id'],
                     'cents':fact['meta'].get('cents'),'sources':sources})
  result['evidence']=evidence
  return result
 except ValueError as exc:raise HTTPException(400,str(exc))

@app.get('/decisions')
def decision_catalog():
 return {'decisions':review_prompts(SYNTHETIC),'scope':'2025 MFJ research prompts','synthetic':True}

@app.get('/explorer.js')
def explorer_js():return FileResponse(root/'explorer.js',media_type='application/javascript')
@app.get('/lineage-ui.js')
def lineage_js():return FileResponse(root/'lineage-ui.js',media_type='application/javascript')
@app.get('/explorer.css')
def explorer_css():return FileResponse(root/'explorer.css',media_type='text/css')

from publish_review import register
register(app, d, SYNTHETIC)
