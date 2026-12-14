"""R16: run the reviewed-bundle runner under a policy-selected checkout.

Three views are always reported: the full draw, the no-exact-repeats subset,
and the fresh-only subset that also excludes prompts repeated from any suite
used as development data for these repairs. The fresh subset is the primary
blind evidence; the others are reported alongside.
"""
import json
from pathlib import Path
import sys
import tempfile
from bench.study13 import run_case,setup,digest
from bench.score13 import grade
from czengine import complete13


def load(p): return json.loads(Path(p).read_text())


def execute(inputs):
    out=[]
    with tempfile.TemporaryDirectory() as td:
        policy=setup(Path(td))
        for x in inputs:
            if set(x)!={'id','q','rows'}: raise ValueError('unexpected input')
            row=run_case('local',x,policy,None)
            row.pop('ns')
            if row['calls'] or row['model_ns']: raise ValueError('unexpected call')
            out.append(row)
    return out


def score(rows,data,keys):
    x={r['id']:r for r in data}; y={r['id']:r for r in rows}
    if not x or len(x)!=len(data) or len(y)!=len(rows) or set(x)!=set(y) or set(x)!=set(keys):
        raise ValueError('missing or duplicate cases')
    ids={g:[] for g in ('good','clarified','miss','partial','extra','wrong','failure')}
    for i in sorted(x):
        r=y[i]
        if (r['arm']!='local' or r['calls']!=0 or r['model_ns']!=0 or r['q']!=x[i]['q'] or
                r['ledger']!=digest(x[i]['rows'].encode())): raise ValueError('identity mismatch')
        ids[grade(r['decision'],keys[i]['outputs'])].append(i)
    n=sum(bool(k['outputs']) for k in keys.values()); good=len(ids['good']); ask=len(ids['clarified'])
    bad=sum(len(ids[k]) for k in ('wrong','extra','partial'))
    return dict(n=len(x),correct=good+ask,answerable=n,complete=good,clarified=ask,unsafe=bad,
                calls=0,ids=ids,passed=not (bad or ids['failure']) and 10*good>=9*n and ask==len(x)-n)


def run(root,target):
    if Path(complete13.__file__).resolve().parent.parent!=Path(target).resolve():
        raise RuntimeError('wrong module')
    b=(root/'questions.json').read_bytes()
    if digest(b)!=load(root/'hashes.json')['questions.json']: raise ValueError('questions')
    return dict(controller=digest(Path(complete13.__file__).read_bytes()),rows=execute(json.loads(b)))


def compare(root,folder,policies):
    hashes=load(root/'hashes.json')
    required={'source.json','questions.json','oracle.json','overlap.json'}
    if not required<=set(hashes): raise ValueError('files')
    for f in required:
        if digest((root/f).read_bytes())!=hashes[f]: raise ValueError(f)
    xs=load(root/'questions.json'); keys=load(root/'oracle.json'); near=load(root/'overlap.json')
    overlap={x['id'] for x in near if x['exact']}
    dev=set()
    dpath=root/'development_repeats.json'
    if dpath.exists(): dev=set(load(dpath))
    fresh=set(keys)-overlap-dev
    report={}
    if len(keys)!=48 or len(near)!=48 or set(keys)!={x['id'] for x in near}: raise ValueError('identity')
    for name in policies:
        rows=load(folder/(name+'.json'))['rows']
        def subset(ids):
            return score([r for r in rows if r['id'] in ids],[x for x in xs if x['id'] in ids],{i:keys[i] for i in ids})
        report[name]={'all':score(rows,xs,keys),'no_repeats':subset(set(keys)-overlap),
                      'fresh':subset(fresh)}
        for kind in sorted({v['suite'] for v in keys.values()}):
            report[name][kind]=subset({i for i in keys if keys[i]['suite']==kind})
    def groups(name,view='all'):
        ids=report[name][view]['ids']
        return set(ids['good']+ids['clarified']),set(ids['wrong']+ids['partial']+ids['extra'])
    good,bad=groups('repaired','fresh'); diff={}
    for name in policies:
        if name=='repaired': continue
        old,unsafe=groups(name,'fresh')
        diff[name]=dict(view='fresh',gained=sorted(good-old),lost=sorted(old-good),
                        new_unsafe=sorted(bad-unsafe),resolved_unsafe=sorted(unsafe-bad))
    return dict(scores=report,against=diff,repeats=sorted(overlap),development_repeats=sorted(dev),
                fresh_ids=sorted(fresh))


if __name__=='__main__':
    mode,base,other=sys.argv[1:4]; root=Path(base)
    if mode=='run': result=run(root,Path(other))
    elif mode=='score': result=compare(root,Path(other),sys.argv[4:])
    else: raise ValueError(mode)
    print(json.dumps(result,sort_keys=True,indent=1))
