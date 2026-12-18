"""R15: build the labeled fixture from the authored file, outside any dispatch path."""
import ast
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import random
import sqlite3
import sys
from bench.draw12 import normalize

ROOT = Path(__file__).resolve().parent
STRATA = (('gap',6,'gap'),('gap-values',6,'gap+values'),('smaller',6,'smaller'),
          ('smaller-gap',6,'smaller+gap'),('values',4,'values'),('repeated',4,'smaller'),
          ('alternative',8,'ask'),('unsupported',8,'ask'))
PLANS = {'ask':set(),'gap':{'gap'},'gap+values':{'gap','values'},'smaller':{'smaller'},
         'smaller+gap':{'smaller','gap'},'values':{'values'}}
KINDS = {kind for kind,_,_ in STRATA}
SEED = 15051


def layout():
    out=[]
    for kind,n,op in STRATA:
        out.extend((kind,op) for _ in range(n))
    return out


def validate(x):
    if not isinstance(x,dict) or set(x)!={'id','kind','q','op','why'}: raise ValueError('fields')
    if type(x['id']) is not int or not 1<=x['id']<=48: raise ValueError('id')
    if not all(isinstance(x[k],str) and x[k].strip() for k in ('kind','q','op','why')): raise ValueError('text')
    if x['kind'] not in KINDS: raise ValueError('kind')
    if x['op'] not in PLANS: raise ValueError('op')
    q=x['q']
    if (q.count('{A}')!=1 or q.count('{B}')!=1 or q.index('{A}')>=q.index('{B}') or
            q.count('{')!=2 or q.count('}')!=2): raise ValueError('placeholders')
    if len(q)>280: raise ValueError('length')


def reference_set():
    pool=set()
    from bench.draw12 import references
    pool.update(references(before=99))
    for name in ('inputs13.json','r11-inst.json','r10-inst.json','stress12.json','contrast13.json'):
        path=ROOT/name
        if not path.exists(): continue
        data=json.loads(path.read_text())
        if isinstance(data,dict): data=list(data.values())
        for item in data:
            if isinstance(item,dict):
                if 'q' in item: pool.add(normalize(item['q']))
                spec=item.get('input')
                if isinstance(spec,dict) and 'q' in spec: pool.add(normalize(spec['q']))
            elif isinstance(item,list) and len(item)>1 and isinstance(item[1],str):
                pool.add(normalize(item[1]))
    path=ROOT/'r13g/questions.json'
    if path.exists():
        for item in json.loads(path.read_text()): pool.add(normalize(item['q']))
    path=ROOT/'r14/questions.json'
    if path.exists():
        for item in json.loads(path.read_text()): pool.add(normalize(item['q']))
    for name in ('test_complete13.py','test_output_roles.py','test_request_guards.py','test_draw_guard13.py'):
        path=ROOT.parent/'tests'/name
        if not path.exists(): continue
        tree=ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node,ast.Constant) and isinstance(node.value,str):
                norm=normalize(node.value)
                if {'aa','bb'}<=set(norm.split()): pool.add(norm)
    return pool


def build(source,folder):
    raw=source.read_bytes(); items=json.loads(raw)
    if not isinstance(items,list) or len(items)!=48: raise ValueError('size')
    for x in items: validate(x)
    if {x['id'] for x in items}!=set(range(1,49)): raise ValueError('ids')
    plan=layout()
    seen=set(); rng=random.Random(SEED); inputs=[]; labels={}; overlap=[]
    ref=sorted(reference_set())
    for x in sorted(items,key=lambda r:r['id']):
        i=x['id']; kind,op=plan[i-1]
        if x['kind']!=kind or x['op']!=op: raise ValueError('stratum '+str(i))
        name='K%02d'%i
        q=x['q'].format(A='North',B='South'); form=normalize(q)
        if form in seen or form!=normalize(x['q']): raise ValueError('duplicate or bad mapping '+name)
        seen.add(form)
        ratio,nearest=max((SequenceMatcher(None,form,p).ratio(),p) for p in ref)
        overlap.append(dict(id=name,form=form,prior=nearest,ratio=round(ratio,4),exact=form in ref))
        a,b=rng.sample(range(1,1000),2)
        rows=f'North X1 verified stock units {a}\nSouth Y2 verified stock units {b}\nNorth X1 draft stock units 9999\n'
        con=sqlite3.connect(':memory:')
        gap,namev=con.execute('select abs(?-?),case when ?<? then \'North\' else \'South\' end',(a,b,a,b)).fetchone()
        con.close()
        result={'gap':[gap,'units'],'smaller':[namev,'name'],'values':[[a,b],'units']}
        outputs={k:result[k] for k in PLANS[op]} if op!='ask' else {}
        inputs.append(dict(id=name,q=q,rows=rows))
        labels[name]=dict(kind=op,outputs=outputs,suite=kind)
    checks={'source.json':hashlib.sha256(raw).hexdigest()}
    for file,value in [('questions.json',inputs),('oracle.json',labels),('overlap.json',overlap),('hashes.json',checks)]:
        payload=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
        with (folder/file).open('xb') as stream: stream.write(payload)
        checks[file]=hashlib.sha256(payload).hexdigest()
    with (folder/'hashes.json').open('w') as stream:
        json.dump(checks,stream,sort_keys=True,indent=2)


if __name__=='__main__': build(Path(sys.argv[1]),Path(sys.argv[2]))
