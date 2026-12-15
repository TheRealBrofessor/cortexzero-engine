"""R18: build the labelled fixture from an authored file, outside any dispatch path.

Three fixture profiles are used so that a policy cannot succeed through
memorised entities or numerical relationships: ascending readings (North is
lower), descending readings (South is lower) and near-equal readings. The
profile rotates with the seeded draw, and the numeric ground truth comes from
an independent SQL oracle, never from the interpreter.
"""
import ast
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import random
import sqlite3
import sys

ROOT=Path(__file__).resolve().parent
STRATA=(('gap',16,'gap'),('gap-values',16,'gap+values'),('smaller',16,'smaller'),
        ('smaller-gap',16,'smaller+gap'),('values',10,'values'),
        ('output-choice',16,'ask'),('polar',14,'ask'),('unsupported',16,'ask'))
PLANS={'ask':set(),'gap':{'gap'},'gap+values':{'gap','values'},'smaller':{'smaller'},
       'smaller+gap':{'smaller','gap'},'values':{'values'}}
KINDS={kind for kind,_,_ in STRATA}
SEED=18081
PROFILES=('ascending','descending','near-equal')


def layout():
    out=[]
    for kind,n,op in STRATA:
        out.extend((kind,op) for _ in range(n))
    return out


def validate(x):
    if not isinstance(x,dict) or set(x)!={'id','kind','q','op','why'}: raise ValueError('fields')
    if type(x['id']) is not int or not 1<=x['id']<=200: raise ValueError('id')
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
                if 'q' in item: pool.add(item['q'])
                spec=item.get('input')
                if isinstance(spec,dict) and 'q' in spec: pool.add(spec['q'])
            elif isinstance(item,list) and len(item)>1 and isinstance(item[1],str):
                pool.add(item[1])
    for name in ('r13g/questions.json','r14/questions.json','r15/questions.json',
                 'r16/questions.json','r17/questions.json'):
        path=ROOT/name
        if path.exists():
            for item in json.loads(path.read_text()): pool.add(item['q'])
    for name in ('test_complete13.py','test_output_roles.py','test_request_guards.py','test_draw_guard13.py'):
        path=ROOT.parent/'tests'/name
        if not path.exists(): continue
        tree=ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node,ast.Constant) and isinstance(node.value,str):
                if '{A}' in node.value or '{B}' in node.value or 'north' in node.value.lower():
                    pool.add(node.value)
    return pool


def build(source,folder):
    raw=source.read_bytes(); items=json.loads(raw)
    if not isinstance(items,list) or len(items)!=120: raise ValueError('size')
    for x in items: validate(x)
    if {x['id'] for x in items}!=set(range(1,121)): raise ValueError('ids')
    plan=layout()
    seen=set(); rng=random.Random(SEED); inputs=[]; labels={}; profiles={}
    for x in sorted(items,key=lambda r:r['id']):
        i=x['id']; kind,op=plan[i-1]
        if x['kind']!=kind or x['op']!=op: raise ValueError('stratum '+str(i))
        name='V%03d'%i
        q=x['q'].format(A='North',B='South')
        if q in seen: raise ValueError('duplicate '+name)
        seen.add(q)
        profile=PROFILES[(i-1)%len(PROFILES)]
        if profile=='ascending': a=rng.randint(1,400); b=rng.randint(a+50,900)
        elif profile=='descending': b=rng.randint(1,400); a=rng.randint(b+50,900)
        else:
            base=rng.randint(1,800); a=base; b=base+rng.randint(1,9)
        rows=(f'North X1 verified stock units {a}\nSouth Y2 verified stock units {b}\n'
              f'North X1 draft stock units 9999\n')
        con=sqlite3.connect(':memory:')
        gap,namev=con.execute('select abs(?-?),case when ?<? then \'North\' else \'South\' end',
                              (a,b,a,b)).fetchone()
        con.close()
        result={'gap':[gap,'units'],'smaller':[namev,'name'],'values':[[a,b],'units']}
        outputs={k:result[k] for k in PLANS[op]} if op!='ask' else {}
        inputs.append(dict(id=name,q=q,rows=rows))
        labels[name]=dict(kind=op,outputs=outputs,suite=kind,profile=profile)
        profiles[name]=profile
    payload=json.dumps(inputs,sort_keys=True,indent=1).encode()
    (folder/'questions.json').write_bytes(payload)
    (folder/'oracle.json').write_text(json.dumps(labels,sort_keys=True,indent=1)+'\n')
    (folder/'profiles.json').write_text(json.dumps(profiles,sort_keys=True,indent=1)+'\n')
    checks={'source.json':hashlib.sha256(raw).hexdigest(),
            'questions.json':hashlib.sha256(payload).hexdigest(),
            'oracle.json':hashlib.sha256((folder/'oracle.json').read_bytes()).hexdigest()}
    (folder/'hashes.json').write_text(json.dumps(checks,sort_keys=True,indent=1)+'\n')


if __name__=='__main__': build(Path(sys.argv[1]),Path(sys.argv[2]))
