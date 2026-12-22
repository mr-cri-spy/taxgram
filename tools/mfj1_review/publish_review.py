"""Create a status-only report from a local audit. No dollar values or identities."""
import json,sys
from pathlib import Path
from run import RULES

def redact(r):
    expected=set(RULES)|set("1040 1a|1040 2b|1040 3a|1040 3b|1040 25a|Allowed rental|1040 9|1040 24|B 4|B 6|A 11|A 8a|A 5b|SE 12|SE 13|8959 line 18".split('|'))
    def rows(key,allowed):
        result=[]
        for row in r[key]:
            f,s=row['field'],row['status']
            if f not in allowed or s not in ('match','difference','unpaired','held'):
                raise ValueError('Unknown report schema')
            result.append([f,s])
        if len(result)!=len(allowed) or set(x[0] for x in result)!=allowed:raise ValueError('Incomplete review')
        return result
    return dict(source=rows('source_checks',expected),reference=rows('reference_only',{'1040 '+x for x in ['10','11a','14','15','22','23','24','37']}|{'Schedule 2 line 21','Voucher amount'}),dates=sum(x['source']!=x['reference'] for x in r['dates']))
if __name__=='__main__':
    data=redact(json.loads(Path(sys.argv[1]).read_text()))
    Path(sys.argv[2]).write_text(json.dumps(data))
