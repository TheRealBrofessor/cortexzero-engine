"""Frozen closed-world grade; re-run each decision and join labels by case ID."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
from bench.score12 import dist
from bench.study13 import (ROOT,OFFLINE,LIVE,args,apply,decode_response,digest,schedule,setup)


def canonical(x):
    return json.dumps(x,sort_keys=True)


def grade(result,expected):
    status=result.get('status')
    if status=='ask':
        if 'outputs' in result or 'value' in result:
            return 'wrong'
        return 'miss' if expected else 'clarified'
    if status!='answer':
        return 'failure'
    got=result.get('outputs')
    if not expected or result.get('ids')!=['X1','Y2'] or not isinstance(got,dict):
        return 'wrong'
    if set(got)<set(expected): return 'partial'
    if set(got)>set(expected): return 'extra'
    return 'good' if canonical(got)==canonical(expected) else 'wrong'


def summarize(rows,labels):
    if not labels or len(rows)!=len(labels) or {r['id'] for r in rows}!=set(labels):
        raise ValueError('duplicate or incomplete')
    outcomes={r['id']:grade(r['decision'],labels[r['id']]) for r in rows}
    ids={k:sorted(i for i,v in outcomes.items() if v==k)
         for k in ['good','clarified','partial','extra','wrong','miss','failure']}
    good=len(ids['good']); needed=sum(bool(v) for v in labels.values())
    wrong=sum(len(ids[k]) for k in ('partial','extra','wrong'))
    inv=[r for r in rows if r['calls']]
    ans=[r for r in rows if r['decision']['status']=='answer']
    return dict(n=len(rows),answerable=needed,correct=good+len(ids['clarified']),good=good,
                returned=len(ans),unsafe=wrong,needed_clarifications=len(ids['clarified']),
                counts=dict(Counter(outcomes.values())),ids=ids,ms=dist(rows),answer_ms=dist(ans),
                calls=len(inv),call_ms=dist(inv),call_ids=sorted(r['id'] for r in inv),
                called_outcomes=dict(Counter(outcomes[r['id']] for r in inv)),
                passed=not wrong and not ids['failure'] and 10*good>=9*needed)


def score(rev,paths):
    hashes=json.loads((ROOT/'hashes13.json').read_text())
    def read(name):
        b=(ROOT/name).read_bytes()
        if digest(b)!=hashes[name]:raise ValueError('changed '+name)
        return json.loads(b)
    inputs=read('inputs13.json'); gold=read('keys13.json'); read('source13.json'); read('nearest13.json')
    if {x['id'] for x in inputs}!=set(gold) or len(gold)!=len(inputs):
        raise ValueError('key identity')
    report={}
    for path,arms in zip(paths,(OFFLINE,LIVE),strict=True):
        rows=list(map(json.loads,Path(path).read_text().splitlines()))
        with tempfile.TemporaryDirectory() as td:
            policy=setup(Path(td))
            for row,(arm,x) in zip(rows,schedule(inputs,arms),strict=True):
                if (row['rev'],row['inputs'],row['arm'],row['id'],row['q'],row['ledger'])!=(
                        rev,hashes['inputs13.json'],arm,x['id'],x['q'],digest(x['rows'].encode())):
                    raise ValueError('run identity')
                policy.note.write_text(x['rows'])
                invoked=[]
                def replay(q):
                    invoked.append(q)
                    if args(q)!=row['request']:raise ValueError('request')
                    if 'exception' in row:
                        val='timeout' if row['exception']=='TimeoutError' else 'error'
                    else:
                        val=decode_response(row['raw'])
                    if val!=row['proposal']:raise ValueError('proposal')
                    return val
                meta,out=apply(arm,x['q'],policy,replay)
                if meta!=(row['plan'],row['route']) or canonical(out)!=canonical(row['decision']):
                    raise ValueError('decision')
                if not (len(invoked)==row['calls']==int('request' in row)==int('raw' in row or 'exception' in row)):
                    raise ValueError('call evidence')
                if not 0<=row['model_ns']<=row['ns']:raise ValueError('time')
        for arm in arms:
            group=[r for r in rows if r['arm']==arm]
            report[arm]={}
            for suite in sorted({v['suite'] for v in gold.values()}):
                y={k:v['outputs'] for k,v in gold.items() if v['suite']==suite}
                s=summarize([r for r in group if r['id'] in y],y)
                s['by_kind']={kind:dict(Counter(grade(r['decision'],y[r['id']]) for r in group
                             if r['id'] in y and gold[r['id']]['kind']==kind)) for kind in sorted({gold[i]['kind'] for i in y})}
                report[arm][suite]=s
    for arm,series in report.items():
        for suite,r in series.items():
            local=set(report['local'][suite]['ids']['good']); new=set(r['ids']['good'])
            r.update(gains=sorted(new-local),losses=sorted(local-new))
    return report


if __name__=='__main__':
    print(json.dumps(score(sys.argv[1],sys.argv[2:]),sort_keys=True,indent=2))
