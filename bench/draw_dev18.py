"""Build the R18 development fixture from the authored development file.

The development draw uses the same fixture builder and the same oracle as the
validation draw, with its own stratum layout and its own seed.
"""
import hashlib,json,random,sqlite3,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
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
        rows=(f'North X1 verified stock units {a}\nSouth Y2 verified stock units {b}\n'
              f'North X1 draft stock units 9999\n')
        con=sqlite3.connect(':memory:')
        gap,namev=con.execute('select abs(?-?),case when ?<? then \'North\' else \'South\' end',
                              (a,b,a,b)).fetchone()
        con.close()
        result={'gap':[gap,'units'],'smaller':[namev,'name'],'values':[[a,b],'units']}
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
