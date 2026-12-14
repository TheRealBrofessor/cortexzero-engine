"""Trace each exact normalized repeat in the R16 draw back to the suite it came from."""
import json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bench.draw12 import normalize

ROOT=Path(__file__).resolve().parent

def forms():
    pool={}
    def add(suite,text):
        pool.setdefault(normalize(text),set()).add(suite)
    for name in ('r13g/questions.json','r14/questions.json','r15/questions.json'):
        p=ROOT/name
        if p.exists():
            for x in json.loads(p.read_text()): add(name.split('/')[0],x['q'])
    for name in ('inputs13.json','r11-inst.json','r10-inst.json','stress12.json','contrast13.json'):
        p=ROOT/name
        if not p.exists(): continue
        data=json.loads(p.read_text())
        if isinstance(data,dict): data=list(data.values())
        for item in data:
            if isinstance(item,dict):
                if 'q' in item: add(name.split('.')[0],item['q'])
                spec=item.get('input')
                if isinstance(spec,dict) and 'q' in spec: add(name.split('.')[0],spec['q'])
            elif isinstance(item,list) and len(item)>1 and isinstance(item[1],str):
                add(name.split('.')[0],item[1])
    return pool

if __name__=='__main__':
    pool=forms()
    over=json.loads((ROOT.parent/'fixture'/'overlap.json').read_text())
    out={}
    for x in over:
        if not x['exact']: continue
        out[x['id']]=sorted(pool.get(x['form'],{'unknown'}))
    print(json.dumps(out,indent=1,sort_keys=True))
    print('exact repeats:',len(out),'of',len(over))
