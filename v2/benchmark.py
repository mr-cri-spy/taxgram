"""Synthetic local measurements. No enterprise capacity claim."""
import time,json,tracemalloc
from engine import knowledge,query,Engine,customer_graph,KG
tracemalloc.start()
def measure(fn):
 start=time.perf_counter();fn();return round((time.perf_counter()-start)*1000,3)
d=knowledge()
r={'triples':len(d.graph(KG)),'load_ms':measure(knowledge),'query_ms':measure(lambda:query(d,'dependencies'))}
facts={'A proceeds':100000,'A negative basis':-80000,'D proceeds':200000,'D negative basis':-150000,'DIV 2a':10000}
r['traversal_ms']=measure(lambda:Engine(d).run('1040 7a',facts))
r['instances_100_ms']=measure(lambda:[customer_graph(str(i),{'1040 1a':{'cents':100,'source':'urn:synthetic:w2'}},d) for i in range(100)])
r['peak_python_bytes']=tracemalloc.get_traced_memory()[1]
print(json.dumps(r,indent=2))
