"""Synthetic-only local explorer. No customer data endpoints."""
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
from engine import knowledge, Engine, query, QUERIES, T, KG, RDF
app=FastAPI(title='TaxGram V2 research')
root=Path(__file__).parent
d=knowledge()
@app.get('/health')
def health(): return {'status':'research','year':2025}
@app.get('/')
def home(): return FileResponse(root/'index.html')
@app.get('/d3.min.js')
def js(): return FileResponse(root/'d3.min.js',media_type='application/javascript')
@app.get('/queries/{name}')
def queries(name:str):
 try:return [[str(x) for x in row] for row in query(d,name)]
 except ValueError:raise HTTPException(404,'Unknown query')
@app.get('/graph')
def graph():
 g=d.graph(KG)
 return {'nodes':[{'id':str(s),'label':str(g.value(s, __import__('rdflib').RDFS.label) or s).split('/')[-1]} for s in set(g.subjects(T.dependsOn,None))|set(g.objects(None,T.dependsOn))],
 'links':[{'source':str(s),'target':str(o)} for s,o in g.subject_objects(T.dependsOn)]}
@app.get('/rule')
def rule(field:str):
 from engine import node
 g=d.graph(KG);r=next(g.subjects(T.output,node(field)),None)
 if not r:raise HTTPException(404,'Rule unavailable')
 return {'rule':str(r),'metadata':[[str(p),str(o)] for p,o in g.predicate_objects(r)]}
