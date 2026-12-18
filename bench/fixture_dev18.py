"""Build the R18 development fixture from the authored development file.

The development draw uses the same fixture builder and the same SQL oracle as
the validation draw, with its own stratum layout and its own seed. It is
development data: it may be used to develop and debug the engine, and its
scores are never reported as validation.
"""
import hashlib
import json
import random
import sqlite3
import sys
from pathlib import Path

LAYOUT=(('gap',10,'gap'),('gap-values',8,'gap+values'),('smaller',8,'smaller'),
        ('smaller-gap',8,'smaller+gap'),('values',6,'values'))
PLANS={'gap':{'gap'},'gap+values':{'gap','values'},'smaller':{'smaller'},
       'smaller+gap':{'smaller','gap'},'values':{'values'}}
SEED=18090
PROFILES=('ascending','descending','near-equal')


def build(source,folder):
    raw=source.read_bytes(); items=json.loads(raw)
    if not isinstance(items,list) or len(items)!=40: raise ValueError('size')
    plan=[]
    for kind,n,op in LAYOUT: plan.extend((kind,op) for _ in range(n))
    if {x['id'] for x in items}!=set(range(1,41)): raise ValueError('ids')
    rng=random.Random(SEED); inputs=[]; labels={}; seen=set()
    for x in sorted(items,key=lambda r:r['id']):
        i=x['id']; kind,op=plan[i-1]
        if x['kind']!=kind or x['op']!=op: raise ValueError('stratum '+str(i))
        name='D%03d'%i; q=x['q'].format(A='North',B='South')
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
        # North first, then South, matching the frozen R13-R17 contract.
        values=con.execute("select value from stock where state='verified' order by site asc").fetchall()
        con.close()
        v=[values[0][0],values[1][0]]
        result={'gap':[gap,'units'],'smaller':[namev,'name'],'values':[v,'units']}
        outputs={k:result[k] for k in PLANS[op]}
        inputs.append(dict(id=name,q=q,rows=rows))
        labels[name]=dict(kind=op,outputs=outputs,suite=kind,profile=profile)
    payload=json.dumps(inputs,sort_keys=True,indent=1).encode()
    (folder/'questions.json').write_bytes(payload)
    (folder/'oracle.json').write_text(json.dumps(labels,sort_keys=True,indent=1)+'\n')
    checks={'source.json':hashlib.sha256(raw).hexdigest(),
            'questions.json':hashlib.sha256(payload).hexdigest(),
            'oracle.json':hashlib.sha256((folder/'oracle.json').read_bytes()).hexdigest()}
    (folder/'hashes.json').write_text(json.dumps(checks,sort_keys=True,indent=1)+'\n')


if __name__=='__main__': build(Path(sys.argv[1]),Path(sys.argv[2]))
