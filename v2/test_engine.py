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
 edge=URIRef('urn:synthetic:cycle')
 g.add((r,T.operand,edge));g.add((edge,T.position,Literal(1)));g.add((edge,T.toNode,node('D 7')))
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

def test_payroll_graph():
 e=Engine(knowledge())
 facts={'Active spouse SS wages':5000000,'Medicare wages':26000000,'SE eligible earnings':1000000}
 assert e.run('SE 6',facts)['cents']==923500
 assert e.run('SE 12',facts)['cents']==141300
 assert e.run('SE 13',facts)['cents']==70700
 assert e.run('8959 18',facts)['cents']==17300
 assert e.run('8960 17',{'8960 12':1000000,'8960 13':27000000})['cents']==38000
 with pytest.raises(ValueError):e.run('SE 12',dict(facts,**{'SE eligible earnings':10000}))
 with pytest.raises(ValueError):Engine(knowledge(),2026).run('SE 12',facts)

def test_extended_draft():
 from extended_draft import generate_extended
 from draft import REQUIRED
 facts={'1040 1a':10000000,'1040 25a':1000000,'1040 2b':100000,
 '1040 3a':50000,'1040 3b':60000,'DIV 2a':10000,'A proceeds':100000,
 'A negative basis':-80000,'D proceeds':200000,'D negative basis':-150000,
 'K1 ordinary':300000,'K1 guaranteed':100000}
 payroll={'Active spouse SS wages':5000000,'Medicare wages':26000000,'SE eligible earnings':1000000}
 review={k:{'dollars':0,'evidence':'synthetic'} for k in REQUIRED}
 for k in ('other_adjustments','other_taxes_excluding_se_medniit','net_investment_income','other_payments','basis_capacity','at_risk_capacity','passive_income','qbi_other_allocable_deductions','qbi_allocable_se_deduction','withholding_1099','other_withholding','estimated_payments','eic','actc','education_credit','adoption_credit','schedule3_line15','medical_expenses','salt_paid','mortgage_deduction','charity_deduction','other_itemized'):
  review[k]={'dollars':0,'evidence':'synthetic'}
 review['itemized_or_standard']['dollars']=31500
 review.update(scope_confirmed=True,reviewer='synthetic',qualified_dividend_worksheet_eligible=True,
  verified_rental_loss_ceiling_dollars=0,payroll_scope_confirmed=True,niit_scope_confirmed=True,rental_scope_confirmed=True,qbi_scope_confirmed=True,rental_is_qbi=False,deduction_scope_confirmed=True,standard_age_blind_count=0)
 result=generate_extended(facts,payroll,review,{'Rental reported loss':100000})
 assert result['fields_cents']['10']==70700
 assert result['fields_cents']['23']==158600
 assert result['fields_cents']['33']==1000000
 assert not result['filing_ready']
 with pytest.raises(ValueError):generate_extended(facts,payroll,{},{})

def test_rental_limits():
 e=Engine(knowledge())
 f={'Rental reported loss':1000000,'Reviewed basis capacity':800000,
    'Reviewed at risk capacity':600000,'Reviewed passive income':200000}
 assert e.run('Rental allowed',f)['cents']==200000
 assert e.run('Rental allowed',dict(f,**{'Reviewed passive income':0}))['cents']==0
 with pytest.raises(ValueError):e.run('Rental allowed',{'Rental reported loss':1000000})

def test_ordered_operands_after_serialization(tmp_path):
 d=knowledge();p=tmp_path/'rules.trig';save(d,p)
 f={'Rental reported loss':1000000,'Reviewed basis capacity':800000,
    'Reviewed at risk capacity':600000,'Reviewed passive income':200000}
 assert Engine(load(p)).run('Rental allowed',f)['cents']==200000

def test_qbi_limit():
 from payroll_rules import operate
 assert operate('qbi_threshold',[39460000])==39460000
 with pytest.raises(ValueError):operate('qbi_threshold',[39460100])
 assert operate('twenty',[1000000])==200000

def test_explorer_views():
 import api
 for view in ('ontology','case','calculation','trace'):
  data=api.graph(view,'1040 9')
  ids={n['id'] for n in data['nodes']}
  assert len(ids)==len(data['nodes'])
  assert all(x['source'] in ids and x['target'] in ids for x in data['links'])
 assert any(n['kind']=='source' for n in api.graph('trace','1040 9')['nodes'])

def test_persisted_knowledge_matches_build():
 assert set(knowledge().graph(KG))==set(build_knowledge().graph(KG))

def test_deduction_limits():
 from payroll_rules import operate
 assert operate('salt_cap',[50000000])==4000000
 assert operate('salt_cap',[60000000])==1000000
 assert operate('medical_floor',[10000000])==750000
 assert operate('standard_add',[200])==320000
 with pytest.raises(ValueError):operate('standard_add',[500])

def test_report_escapes():
 from render_draft import render
 html=render({'fields_cents':{'<script>':100},'trace':[]})
 assert '<script>' not in html and '&lt;script&gt;' in html

def test_untrusted_fact_overrides():
 with pytest.raises(ValueError):Engine(knowledge(),2026).run('1040 7a',{'1040 7a':100})
 with pytest.raises(ValueError):Engine(knowledge()).run('bogus',{'bogus':100})
 with pytest.raises(ValueError):Engine(knowledge()).run('1040 7a',{'unrecognized':100})
 with pytest.raises(ValueError):Engine(knowledge()).run('1040 7a',{'1040 16':100})

def test_reference_comparison_is_separate():
 from validate_draft import compare_fields
 rows=compare_fields({'1a':10000,'16':20000,'24':0},
                     {'f1_47[0]':'100','f2_08[0]':'199','f2_16[0]':''})
 assert [rows[k]['status'] for k in ('1a','16','24')]==['match','difference','unpaired']
 with pytest.raises(ValueError):compare_fields({'unknown':0},{})

def test_all_tax_table_rows_against_brackets():
 from tax_worksheet import TABLE,rounded
 from decimal import Decimal
 for row in TABLE:
  lo,hi,t=map(int,(row['lower'],row['upper'],row['tax']))
  x=(Decimal(lo)+Decimal(hi))/2
  tax=min(x,Decimal(23850))*Decimal('.10')+max(Decimal(0),min(x,Decimal(96950))-23850)*Decimal('.12')+max(Decimal(0),x-96950)*Decimal('.22')
  assert rounded(tax)==t

def test_extended_payment_breakdown():
 from extended_draft import generate_extended
 from draft import REQUIRED
 facts={'1040 1a':10000000,'1040 25a':1000000,'1040 2b':100000,
 '1040 3a':50000,'1040 3b':60000,'DIV 2a':10000,'A proceeds':100000,
 'A negative basis':-80000,'D proceeds':200000,'D negative basis':-150000,
 'K1 ordinary':300000,'K1 guaranteed':100000}
 payroll={'Active spouse SS wages':5000000,'Medicare wages':26000000,'SE eligible earnings':1000000}
 keys=set(REQUIRED)|set('other_adjustments other_taxes_excluding_se_medniit net_investment_income basis_capacity at_risk_capacity passive_income qbi_other_allocable_deductions qbi_allocable_se_deduction medical_expenses salt_paid mortgage_deduction charity_deduction other_itemized withholding_1099 other_withholding estimated_payments eic actc education_credit adoption_credit schedule3_line15'.split())
 review={k:{'dollars':0,'evidence':'synthetic'} for k in keys}
 for k,n in [('withholding_1099',10),('other_withholding',20),('estimated_payments',30),('eic',40),('actc',50)]:
  review[k]['dollars']=n
 review.update(scope_confirmed=True,reviewer='synthetic',qualified_dividend_worksheet_eligible=True,
 payroll_scope_confirmed=True,niit_scope_confirmed=True,rental_scope_confirmed=True,
 qbi_scope_confirmed=True,rental_is_qbi=False,deduction_scope_confirmed=True,standard_age_blind_count=0)
 f=generate_extended(facts,payroll,review,{'Rental reported loss':100000})['fields_cents']
 assert f['25d']==1003000 and f['32']==9000 and f['33']==1015000

def test_provisional_source_checks():
 from mfj_adapter import normalize,payroll_facts
 with pytest.raises(ValueError,match='Confirm distinct'):
  normalize([])
 with pytest.raises(ValueError,match='Ambiguous source identity'):
  normalize([],provisional=True)
 with pytest.raises(ValueError,match='Confirm payroll'):
  payroll_facts([])
 with pytest.raises(ValueError,match='Unresolved payroll'):
  payroll_facts([],provisional=True)
