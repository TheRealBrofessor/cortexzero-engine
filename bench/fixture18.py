"""Build the R18 validation fixture from an authored draw, with an SQL oracle.

Three fixture profiles are used so a policy cannot succeed through memorised
entities or numerical relationships: ascending readings (North is lower),
descending readings (South is lower) and near-equal readings. The profile
rotates with the seeded draw, and every numeric expectation comes from an
independent SQL query, never from the interpreter.

The overlap file records, for every prompt, the nearest historical prompt and
its similarity, so the novelty analysis can be re-run from the archive.
"""
import hashlib
import json
from pathlib import Path
import random
import sqlite3
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bench.novelty18 import normalize,reference_pool

STRATA=(('gap',16,'gap'),('gap-values',16,'gap+values'),('smaller',16,'smaller'),
        ('smaller-gap',16,'smaller+gap'),('values',10,'values'),
        ('output-choice',16,'ask'),('polar',14,'ask'),('unsupported',16,'ask'))
PLANS={'ask':set(),'gap':{'gap'},'gap+values':{'gap','values'},'smaller':{'smaller'},
       'smaller+gap':{'smaller','gap'},'values':{'values'}}
KINDS={kind for kind,_,_ in STRATA}
SEED=18081
PROFILES=('ascending','descending','near-equal')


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


def build(source,folder):
    raw=source.read_bytes(); items=json.loads(raw)
    if not isinstance(items,list) or len(items)!=120: raise ValueError('size')
    for x in items: validate(x)
    if {x['id'] for x in items}!=set(range(1,121)): raise ValueError('ids')
    plan=[]
    for kind,n,op in STRATA: plan.extend((kind,op) for _ in range(n))
    seen=set(); rng=random.Random(SEED); inputs=[]; labels={}; profiles={}
    for x in sorted(items,key=lambda r:r['id']):
        i=x['id']; kind,op=plan[i-1]
        if x['kind']!=kind or x['op']!=op: raise ValueError('stratum '+str(i))
        name='V%03d'%i; q=x['q'].format(A='North',B='South')
        if q in seen: raise ValueError('duplicate '+name)
        seen.add(q)
        profile=PROFILES[(i-1)%len(PROFILES)]
        if profile=='ascending': a=rng.randint(1,400); b=rng.randint(a+50,900)
        elif profile=='descending': b=rng.randint(1,400); a=rng.randint(b+50,900)
        else:
            base=rng.randint(1,800); a=base; b=base+rng.randint(1,9)
        rows=('North X1 verified stock units %d\nSouth Y2 verified stock units %d\n'
              'North X1 draft stock units 9999\n' % (a,b))
        con=sqlite3.connect(':memory:')
        con.execute('create table stock(site text,ident text,state text,metric text,units text,value int)')
        con.executemany('insert into stock values (?,?,?,?,?,?)',
                        [('North','X1','verified','stock','units',a),
                         ('South','Y2','verified','stock','units',b),
                         ('North','X1','draft','stock','units',9999)])
        gap,namev=con.execute(
            "select abs((select value from stock where site='North' and state='verified')"
            "-(select value from stock where site='South' and state='verified')),"
            "case when (select value from stock where site='North' and state='verified')"
            "<(select value from stock where site='South' and state='verified')"
            " then 'North' else 'South' end").fetchone()
        values=con.execute("select value from stock where state='verified' order by site desc").fetchall()
        con.close()
        v=[values[0][0],values[1][0]]
        result={'gap':[gap,'units'],'smaller':[namev,'name'],'values':[v,'units']}
        outputs={k:result[k] for k in PLANS[op]} if op!='ask' else {}
        inputs.append(dict(id=name,q=q,rows=rows))
        labels[name]=dict(kind=op,outputs=outputs,suite=kind,profile=profile)
        profiles[name]=profile
    payload=json.dumps(inputs,sort_keys=True,indent=1).encode()
    (folder/'questions.json').write_bytes(payload)
    (folder/'oracle.json').write_text(json.dumps(labels,sort_keys=True,indent=1)+'\n')
    (folder/'profiles.json').write_text(json.dumps(profiles,sort_keys=True,indent=1)+'\n')
    from difflib import SequenceMatcher
    pool=sorted(reference_pool()); poolset=set(pool)
    overlap=[]
    for item in inputs:
        form=normalize(item['q'])
        ratio,nearest=max((SequenceMatcher(None,form,p).ratio(),p) for p in pool)
        overlap.append(dict(id=item['id'],form=form,prior=nearest,ratio=round(ratio,4),
                            exact=form in poolset))
    (folder/'overlap.json').write_text(json.dumps(overlap,sort_keys=True,indent=1)+'\n')
    checks={'source.json':hashlib.sha256(raw).hexdigest(),
            'questions.json':hashlib.sha256(payload).hexdigest(),
            'oracle.json':hashlib.sha256((folder/'oracle.json').read_bytes()).hexdigest(),
            'overlap.json':hashlib.sha256((folder/'overlap.json').read_bytes()).hexdigest()}
    (folder/'hashes.json').write_text(json.dumps(checks,sort_keys=True,indent=1)+'\n')


if __name__=='__main__': build(Path(sys.argv[1]),Path(sys.argv[2]))
