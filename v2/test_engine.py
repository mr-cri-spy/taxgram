import pytest
from rdflib import Literal, RDF
from engine import *

def test_persistence(tmp_path):
 p=tmp_path/'g.trig';save(knowledge(),p)
 d=load(p);assert check(d.graph(KG))
 assert query(d,'mfj_rules')
def test_execution():
 e=Engine(knowledge())
 r=e.run('1040 7a',{'A proceeds':10000,'A negative basis':-8000,'D proceeds':20000,'D negative basis':-15000,'DIV 2a':1000})
 assert r['cents']==8000
 assert len(r['trace'])>3
def test_missing_and_version():
 with pytest.raises(ValueError):Engine(knowledge()).run('1040 9',{})
 with pytest.raises(ValueError):Engine(knowledge(),2026).run('1040 7a',{})
 with pytest.raises(ValueError):Engine(knowledge(),2025,'Single').run('1040 7a',{})
def test_no_expected_override():
 with pytest.raises(ValueError):Engine(knowledge()).run('1040 7a',{'1040 7a':123})
def test_no_query_injection():
 with pytest.raises(ValueError):query(knowledge(),'SERVICE <https://example.org>')
def test_invalid_dates():
 g=knowledge().graph(KG);r=next(g.subjects(RDF.type,T.TaxRule))
 g.set((r,T.validTo,Literal('2024-01-01',datatype=XSD.date)))
 assert not check(g)
def test_case_separation():
 d=knowledge()
 customer_graph('alpha',{'1040 1a':{'cents':100,'source':'urn:synthetic:a'}},d)
 customer_graph('beta',{'1040 1a':{'cents':200,'source':'urn:synthetic:b'}},d)
 a=d.graph(URIRef('urn:taxgram:case:alpha'))
 b=d.graph(URIRef('urn:taxgram:case:beta'))
 assert set(a.objects(None,T.cents))=={Literal(100)}
 assert set(b.objects(None,T.cents))=={Literal(200)}
 assert not list(d.graph(KG).triples((None,T.cents,None)))
def test_cycle():
 d=knowledge();g=d.graph(KG)
 r=next(g.subjects(T.output,node('D 7')))
 g.add((r,T.requires,node('D 7')))
 with pytest.raises(ValueError,match='Circular'):
  Engine(d).run('D 7',{'A proceeds':1,'A negative basis':0})
