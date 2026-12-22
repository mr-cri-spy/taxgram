import pytest
from rdflib import Literal, RDF
from engine import *

def test_persistence(tmp_path):
 p=tmp_path/'g.trig';save(knowledge(),p)
 d=load(p);assert check(d.graph(KG))
 assert query(d,'mfj_rules')
def test_execution():
 e=Engine(knowledge())
 r=e.run('1040 7a',{'A proceeds':100000,'A negative basis':-80000,'D proceeds':200000,'D negative basis':-150000,'DIV 2a':10000})
 assert r['cents']==80000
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
def test_worksheet():
 from tax_worksheet import ordinary,worksheet
 assert ordinary(100000)==11828
 assert worksheet(50000,1000,2000,eligible=True)['tax']==ordinary(47000)
 assert worksheet(150000,1000,2000,eligible=True)['tax']==ordinary(147000)+450
 with pytest.raises(ValueError):worksheet(1000,0,0)
def test_worksheet_threshold():
 from tax_worksheet import worksheet
 r=worksheet(100000,10000,0,eligible=True)
 assert r['zero']==6700 and r['fifteen']==3300
def test_draft_gates():
 from draft import generate,REQUIRED
 with pytest.raises(ValueError):generate({}, {})
 review={'scope_confirmed':True,'reviewer':'synthetic','qualified_dividend_worksheet_eligible':True}
 with pytest.raises(ValueError):generate({},review)
def test_draft_synthetic():
 from draft import generate,REQUIRED
 facts={'1040 1a':10000000,'1040 2b':100000,'1040 3a':50000,'1040 3b':60000,
 'DIV 2a':10000,'A proceeds':100000,'A negative basis':-80000,
 'D proceeds':200000,'D negative basis':-150000,'K1 ordinary':300000,'K1 guaranteed':100000}
 review={k:{'dollars':0,'evidence':'synthetic fixture'} for k in REQUIRED}
 review['itemized_or_standard']['dollars']=31500
 review.update(scope_confirmed=True,reviewer='synthetic',qualified_dividend_worksheet_eligible=True,
               verified_rental_loss_ceiling_dollars=0)
 r=generate(facts,review)
 assert r['fields_cents']['7a']==80000
 assert r['fields_cents']['8']==400000
 assert r['fields_cents']['24']>0 and not r['filing_ready']
