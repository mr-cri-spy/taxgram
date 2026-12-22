"""Read-only projections of the persisted knowledge graph and synthetic case."""
from functools import lru_cache
from urllib.parse import unquote
from engine import T, KG, RDF, RDFS, node, customer_graph, Engine
from display import field_display, source_display, rule_display

def label(identifier):
    return unquote(str(identifier).split('/')[-1])

class Explorer:
    def __init__(self, dataset, facts, targets):
        self.dataset = dataset
        self.g = dataset.graph(KG)
        self.facts = facts
        self.targets = targets

    @lru_cache(maxsize=32)
    def project(self, scope='knowledge', field='1040 9'):
        if scope not in ('knowledge', 'case', 'trace') or field not in self.targets:
            raise ValueError('Unsupported scope or field')
        g = self.g
        nodes, edges = {}, {}
        def add(n, kind, title=None, **meta):
            if n is None:return
            key=str(n)
            display=meta.pop('display',None)
            if key not in nodes:
                nodes[key]={'id':key,'kind':kind,'label':title or label(n),'meta':meta}
            else:
                nodes[key]['meta'].update(meta)
            if display:nodes[key]['display']=display
        def link(a,b,kind,**meta):
            if a is None or b is None:return
            key=(str(a),str(b),kind)
            edges[key]={'source':str(a),'target':str(b),'kind':kind,'meta':meta}
        def source(s):
            if s is None:return
            url=str(s)
            title=url.split('/')[-1] if url.startswith('https://') else url
            from rdflib import URIRef
            from urllib.parse import urldefrag
            base=URIRef(urldefrag(url)[0])
            inventory_status=g.value(base,T.status)
            add(s,'source',title,url=url,verification=str(inventory_status or 'Citation reference; retrieval not established'),
                display=source_display(url))
        rules=list(g.subjects(RDF.type,T.TaxRule))
        outputs={g.value(r,T.output) for r in rules}
        for r in rules:
            out=g.value(r,T.output)
            if out is None:continue
            out_label=str(g.value(out,RDFS.label) or label(out))
            add(out,'calculation',out_label,display=field_display(out_label))
            meta={k:str(g.value(r,T[k]) or '') for k in
                  ('operation','year','status','version','validFrom','validTo','filingStatus')}
            add(r,'rule','Rule · '+label(r),display=rule_display(out_label,meta['operation']),**meta)
            link(out,r,'CALCULATED_BY')
            for s in set(g.objects(r,T.source)) | set(g.objects(r,T.supportedBy)):
                source(s);link(r,s,'SUPPORTED_BY')
            for operand in g.objects(r,T.operand):
                inp=g.value(operand,T.toNode)
                if inp is None:continue
                if inp not in outputs:
                    add(inp,'input',label(inp),display=field_display(label(inp)))
                link(out,inp,'DEPENDS_ON',
                     position=str(g.value(operand,T.position) or '0'),
                     validFrom=str(g.value(operand,T.validFrom) or ''),
                     validTo=str(g.value(operand,T.validTo) or ''),
                     version=str(g.value(operand,T.version) or ''))
        values={}
        if scope != 'knowledge':
            from rdflib import URIRef
            case=customer_graph('explorersynthetic',
                 {k:{'cents':v,'source':'urn:taxgram:synthetic:'+str(i)}
                  for i,(k,v) in enumerate(self.facts.items())},
                 self.dataset.__class__()).graph(URIRef('urn:taxgram:case:explorersynthetic'))
            for fact,concept in case.subject_objects(T.concept):
                if str(concept) not in nodes:continue
                cents=int(case.value(fact,T.cents))
                s=case.value(fact,T.source)
                add(fact,'evidence','Evidence · '+label(concept),cents=cents,synthetic=True,
                    display=dict(name='Sample evidence · '+field_display(label(concept))['name'],
                                 reference=label(concept),context='Synthetic evidence'))
                source(s);link(concept,fact,'HAS_EVIDENCE');link(fact,s,'FROM_SOURCE')
                values[str(concept)]=cents
            for target in self.targets:
                run=Engine(self.dataset).run(target,self.facts)
                values.update({step['field']:step['cents'] for step in run['trace']})
            for n,v in values.items():
                if n in nodes:nodes[n]['meta']['syntheticCents']=v
        if scope=='trace':
            # Follow outgoing relationships from the requested field, including its evidence and citations.
            reached={str(node(field))}
            pending=list(reached)
            adj={}
            for a,b,_ in edges:adj.setdefault(a,[]).append(b)
            while pending:
                for b in adj.get(pending.pop(),[]):
                    if b not in reached:reached.add(b);pending.append(b)
            nodes={k:v for k,v in nodes.items() if k in reached}
            edges={k:v for k,v in edges.items() if k[0] in reached and k[1] in reached}
        return {'nodes':list(nodes.values()),'links':list(edges.values()),
                'scope':scope,'field':field,'year':2025,'synthetic':scope!='knowledge',
                'targets':list(self.targets)}
