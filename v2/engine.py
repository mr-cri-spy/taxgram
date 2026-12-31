"""Bounded 2025 MFJ research graph. All monetary values are integer cents."""
from pathlib import Path
from rdflib import Dataset, Graph, Namespace, RDF, RDFS, Literal, URIRef, XSD
from pyshacl import validate
from decimal import Decimal
from payroll_rules import EXTRA, operate
from rental_rules import RULES as RENTAL
from qbi_rules import RULES as QBI
from return_rules import RULES as RETURN
from deduction_rules import RULES as DEDUCTIONS
from urllib.parse import quote
import json

T = Namespace('https://taxgram.example/ontology/')
K = Namespace('https://taxgram.example/id/2025/')
KG = URIRef('urn:taxgram:knowledge:2025:v1')
IRS = 'https://www.irs.gov/pub/irs-prior/'
# Restricted covered securities, no adjustments, no other capital items.
RULES = {
 '8949 A': ('f8949',1,'sum',['A proceeds','A negative basis']),
 '8949 D': ('f8949',2,'sum',['D proceeds','D negative basis']),
 'D 1b': ('f1040sd',1,'sum',['8949 A']),
 'D 7': ('f1040sd',1,'sum',['D 1b']),
 'D 8b': ('f1040sd',1,'sum',['8949 D']),
 'D 13': ('f1040sd',1,'sum',['DIV 2a']),
 'D 15': ('f1040sd',1,'sum',['D 8b','D 13']),
 'D 16': ('f1040sd',2,'sum',['D 7','D 15']),
 '1040 7a': ('f1040',1,'sum',['D 16']),
 'E 28': ('f1040se',2,'sum',['K1 ordinary','K1 guaranteed']),
 'E 30': ('f1040se',2,'sum',['E 28']),
 'E 32': ('f1040se',2,'sum',['E 30','Allowed rental']),
 'E 41': ('f1040se',2,'sum',['E 32']),
 'Sch 1 5': ('f1040s1',1,'sum',['E 41']),
 'Sch 1 10': ('f1040s1',1,'sum',['Sch 1 5']),
 '1040 8': ('f1040',1,'sum',['Sch 1 10']),
 '1040 9': ('f1040',1,'sum',['1040 1a','1040 2b','1040 3b','1040 7a','1040 8']),
}
def node(k): return K[quote(k,safe='')]
def build_knowledge():
 d=Dataset();g=d.graph(KG)
 inventory=Path(__file__).with_name('sources.json')
 if inventory.exists():
  for entry in json.loads(inventory.read_text()):
   u=URIRef(entry['url'])
   g.add((u,RDF.type,T.Publication))
   for key in ('sha256','retrieved_at','status','year'):
    if key in entry:g.add((u,T[key],Literal(entry[key])))
 for cls in ['Taxpayer','Spouse','Household','FilingStatus','TaxYear','FinancialAccount','Transaction','Income','Deduction','Credit','TaxRule','IRSForm','FormField','Schedule','Publication','Evidence','Calculation','TaxReturn','Relationship']:
  g.add((T[cls],RDF.type,RDFS.Class))
 combined=dict(RULES)
 combined.update({k:(form,page,op,deps) for k,(op,deps,form,page) in EXTRA.items()})
 combined.update({k:(form,page,op,deps) for k,(op,deps,form,page) in RENTAL.items()})
 combined.update({k:(form,page,op,deps) for k,(op,deps,form,page) in QBI.items()})
 combined.update({k:(form,page,op,deps) for k,(op,deps,form,page) in RETURN.items()})
 combined.update({k:(form,page,op,deps) for k,(op,deps,form,page) in DEDUCTIONS.items()})
 for target,(form,page,op,deps) in combined.items():
  r=K['rule/'+quote(target,safe='')];n=node(target);src=URIRef(IRS+form+'--2025.pdf#page='+str(page))
  g.add((n,RDF.type,T.FormField));g.add((n,RDFS.label,Literal(target)))
  for prop,val in [(RDF.type,T.TaxRule),(T.output,n),(T.source,src),(T.operation,Literal(op)),(T.year,Literal(2025)),(T.status,Literal('candidate')),(T.validFrom,Literal('2025-01-01',datatype=XSD.date)),(T.validTo,Literal('2026-01-01',datatype=XSD.date)),(T.filingStatus,T.MFJ),(T.version,Literal('2025.1'))]:
   g.add((r,prop,val))
  if target.startswith('Rental '):
   g.add((r,T.supportedBy,URIRef(IRS+'i1065sk1--2025.pdf')))
  if target.startswith('8995 ') or target.startswith('QBI '):
   g.add((r,T.supportedBy,URIRef(IRS+'i8995--2025.pdf')))
  for position,k in enumerate(deps):
   edge=K['edge/'+quote(target+'|'+k,safe='')]
   g.add((r,T.requires,node(k)));g.add((r,T.operand,edge));g.add((edge,T.position,Literal(position)));g.add((n,T.dependsOn,node(k)))
   for prop,val in [(RDF.type,T.Relationship),(T.fromNode,n),(T.toNode,node(k)),(T.kind,T.dependsOn),(T.source,src),(T.year,Literal(2025)),(T.validFrom,Literal('2025-01-01',datatype=XSD.date)),(T.validTo,Literal('2026-01-01',datatype=XSD.date)),(T.version,Literal('2025.1'))]:
    g.add((edge,prop,val))
 return d
SHAPES = '''
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix t: <https://taxgram.example/ontology/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
t:RuleShape a sh:NodeShape; sh:targetClass t:TaxRule;
 sh:property [sh:path t:source; sh:minCount 1; sh:maxCount 1; sh:nodeKind sh:IRI];
 sh:property [sh:path t:output; sh:minCount 1; sh:maxCount 1];
 sh:property [sh:path t:year; sh:minCount 1; sh:datatype xsd:integer];
 sh:property [sh:path t:validFrom; sh:minCount 1; sh:datatype xsd:date];
 sh:property [sh:path t:validTo; sh:minCount 1; sh:datatype xsd:date];
 sh:sparql [sh:message "Invalid validity range"; sh:select """SELECT $this WHERE { $this <https://taxgram.example/ontology/validFrom> ?a; <https://taxgram.example/ontology/validTo> ?b . FILTER (?a >= ?b) }"""] .
'''
def check(g):
 return validate(g,shacl_graph=Graph().parse(data=SHAPES,format='turtle'))[0]
def knowledge():
 # Runtime reads the persisted, versioned graph created before taxpayer input.
 return load(Path(__file__).with_name('knowledge.trig'))

def load(path):
 d=Dataset();d.parse(path,format='trig');return d
def save(d,path): d.serialize(destination=str(path),format='trig')
class Engine:
 def __init__(self,dataset,year=2025,status='MFJ'):
  self.g=dataset.graph(KG);self.year=year;self.status=status
 def active_rules(self):
  """Index eligible rules once per traversal, with ordered operands."""
  if self.year!=2025 or self.status!='MFJ':
   raise ValueError('Unsupported tax year or filing status')
  rules={}
  for r in self.g.subjects(RDF.type,T.TaxRule):
   if int(self.g.value(r,T.year))!=self.year or self.status!='MFJ':continue
   start=str(self.g.value(r,T.validFrom));end=str(self.g.value(r,T.validTo))
   if not start <= f'{self.year}-12-31' < end:continue
   if self.g.value(r,T.filingStatus)!=T.MFJ:continue
   if self.g.value(r,T.status)!=Literal('candidate'):continue
   out=self.g.value(r,T.output)
   operands=list(self.g.objects(r,T.operand))
   operands.sort(key=lambda edge:int(self.g.value(edge,T.position)))
   ordered=[self.g.value(edge,T.toNode) for edge in operands]
   if set(ordered)!=set(self.g.objects(r,T.requires)) or len(ordered)!=len(set(ordered)):
    raise ValueError('Invalid or duplicate rule operands')
   if out in rules:raise ValueError('Ambiguous rule output')
   rules[out]=(r,ordered)
  return rules
 def run(self,target,facts):
  rules=self.active_rules()
  all_outputs=set(self.g.objects(None,T.output))
  all_inputs=set(self.g.objects(None,T.requires))
  if node('1040 25a') not in all_outputs:all_inputs.add(node('1040 25a'))
  if node(target) not in rules:raise ValueError('Unsupported calculation target: '+target)
  vals={};trace=[];active=set()
  for k,v in facts.items():
   n=node(k)
   if n in all_outputs:raise ValueError('Derived field supplied as input: '+k)
   if n not in all_inputs:raise ValueError('Unknown input concept: '+k)
   if type(v) is not int:raise ValueError('Integer cents required')
   vals[n]=v
  def visit(n):
   if n in vals:return vals[n]
   if n in active:raise ValueError('Circular dependency')
   if n not in rules:raise ValueError('Missing or unsupported input: '+str(n))
   active.add(n);r,deps=rules[n]
   values=[visit(x) for x in deps]
   vals[n]=operate(str(self.g.value(r,T.operation)),values);active.remove(n)
   trace.append(dict(field=str(n),cents=vals[n],rule=str(r),source=str(self.g.value(r,T.source)),inputs=list(map(str,deps)),state='candidate'))
   return vals[n]
  return dict(cents=visit(node(target)),trace=trace,review_required=True)
if __name__=='__main__':
 d=build_knowledge();assert check(d.graph(KG));save(d,Path(__file__).with_name('knowledge.trig'))

QUERIES = {
 'mfj_rules': 'SELECT ?rule ?field WHERE { ?rule t:filingStatus t:MFJ; t:output ?field }',
 'year_rules': 'SELECT ?rule ?year WHERE { ?rule a t:TaxRule; t:year ?year }',
 'dependencies': 'SELECT DISTINCT ?field ?input WHERE { ?field t:dependsOn+ ?input }',
 'sources': 'SELECT ?rule ?source WHERE { ?rule a t:TaxRule; t:source ?source }',
 'lineage': 'SELECT DISTINCT ?a ?b WHERE { ?a t:dependsOn+ ?b }',
}
def query(dataset,name):
 # Fixed read-only queries over the shared graph only. No SERVICE or user query text.
 if name not in QUERIES: raise ValueError('Unknown query')
 return list(dataset.graph(KG).query('PREFIX t: <'+str(T)+'> '+QUERIES[name]))

def customer_graph(case_id, facts, dataset=None):
 # Opaque case IDs only. Caller must enforce tenant authorization before access.
 if not case_id.isalnum(): raise ValueError('Invalid case identifier')
 d=dataset if dataset is not None else knowledge()
 g=d.graph(URIRef('urn:taxgram:case:'+case_id))
 for concept, fact in facts.items():
  if type(fact['cents']) is not int or not fact.get('source'): raise ValueError('Unverified fact')
  n=URIRef('urn:taxgram:fact:'+case_id+':'+quote(concept,safe=''))
  g.add((n,RDF.type,T.Evidence));g.add((n,T.concept,node(concept)))
  g.add((n,T.cents,Literal(fact['cents'])));g.add((n,T.source,URIRef(fact['source'])))
 return d
