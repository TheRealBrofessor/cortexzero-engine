"""Check the R11 fresh set against every prior prompt reference."""
import json,re,sys
from pathlib import Path
norm=lambda q:tuple(re.findall('[a-z0-9]+',q.lower()))
def references():
    prior=[]
    for p in ['bench/cases5.json','bench/r7.json','bench/r8.json','bench/r10.json','bench/r11.json']:
        path=Path(p)
        if not path.exists():continue
        for c in json.load(open(path)):
            if isinstance(c,dict) and 'input' in c:prior.append(c['input']['q'])
            elif isinstance(c,dict) and 'q' in c:prior.append(c['q'])
    prior += ['Absolute difference between North and South?','Which is smaller, North or South?']
    from bench.intent8 import TRAIN
    prior += [q for v in TRAIN.values() for q in v]
    return {norm(q) for q in prior}
if __name__=='__main__':
    seen=references();items=json.load(open(sys.argv[1]));assert len(items)==48
    hits=[]
    for x in items:
        q=norm(x['q'].replace('{A}','North').replace('{B}','South'))
        if q in seen:hits.append(x['id'])
    print(len(seen),'reference prompts;',len(items),'items; exact normalized overlap:',hits)
    assert not hits
