from api import explorer, SYNTHETIC
from engine import node

def test_knowledge_projection_is_connected_to_persisted_rules():
    p=explorer.project('knowledge')
    nodes={n['id']:n for n in p['nodes']}
    assert len(nodes)>100
    assert all(l['source'] in nodes and l['target'] in nodes for l in p['links'])
    assert any(l['kind']=='DEPENDS_ON' and l['source']==str(node('1040 9')) for l in p['links'])
    assert all(n['kind']!='evidence' and 'syntheticCents' not in n['meta'] for n in nodes.values())
    rules=[n for n in nodes.values() if n['kind']=='rule']
    assert rules and all(n['meta']['year']=='2025' and n['meta']['status']=='candidate' for n in rules)

def test_synthetic_trace_is_bounded_and_explained():
    p=explorer.project('trace','1040 9')
    nodes={n['id']:n for n in p['nodes']}
    assert str(node('1040 9')) in nodes
    assert 'syntheticCents' in nodes[str(node('1040 9'))]['meta']
    assert {'DEPENDS_ON','CALCULATED_BY','SUPPORTED_BY','HAS_EVIDENCE','FROM_SOURCE'} <= {l['kind'] for l in p['links']}
    assert all(l['source'] in nodes and l['target'] in nodes for l in p['links'])
    assert all(n['meta'].get('synthetic') for n in nodes.values() if n['kind']=='evidence')
    assert all(n['meta'].get('url','').startswith(('https://www.irs.gov/','urn:taxgram:synthetic:'))
               for n in nodes.values() if n['kind']=='source')

def test_invalid_projection_rejected():
    import pytest
    with pytest.raises(ValueError):explorer.project('private')
    with pytest.raises(ValueError):explorer.project('trace','not a field')
