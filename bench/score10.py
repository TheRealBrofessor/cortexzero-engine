"""Score R10 rows against the frozen labels (separate step from measurement)."""
import json,statistics as st,sys
from bench.result10 import grade

def load_labels(path='bench/r10-inst.json'):
    items=json.load(open(path))
    gold={c['input']['id']:c for c in items}
    if len(gold)!=len(items):raise ValueError('duplicate ids')
    return gold

def classify(key):
    if key==['ask']:return 'ask'
    return key[1]

def score(rows,gold):
    if not rows:raise ValueError('incomplete')
    arms=sorted({r['arm'] for r in rows})
    ids=set(gold)
    report={}
    for arm in arms:
        subset=[r for r in rows if r['arm']==arm]
        if {r['id'] for r in subset}!=ids:raise ValueError('incomplete')
        for variant in ('raw','gated'):
            key='raw_decision' if variant=='raw' else 'gated_decision'
            per={}
            for cls in ('gap','smaller','ask'):
                group=[r for r in subset if classify(gold[r['id']]['key'])==cls]
                ok=[r for r in group if grade(r[key],gold[r['id']]['key'])]
                ans=[r for r in group if r[key]['status']=='answer']
                per[cls]=dict(n=len(group),correct=len(ok),answers=len(ans),
                    good_answers=sum(r[key]['status']=='answer' and grade(r[key],gold[r['id']]['key']) for r in group),
                    wrong=sorted(r['id'] for r in ans if not grade(r[key],gold[r['id']]['key'])),
                    asks=sum(r[key]['status']=='ask' for r in group),
                    good_asks=sum(r[key]['status']=='ask' and grade(r[key],gold[r['id']]['key']) for r in group))
            allg=subset
            okall=[r for r in allg if grade(r[key],gold[r['id']]['key'])]
            ansall=[r for r in allg if r[key]['status']=='answer']
            report[arm+'-'+variant]=dict(n=len(allg),correct=len(okall),
                answers=len(ansall),
                good_answers=sum(r[key]['status']=='answer' and grade(r[key],gold[r['id']]['key']) for r in allg),
                wrong=sorted(r['id'] for r in ansall if not grade(r[key],gold[r['id']]['key'])),
                asks=sum(r[key]['status']=='ask' for r in allg),
                good_asks=sum(r[key]['status']=='ask' and grade(r[key],gold[r['id']]['key']) for r in allg),
                blocked=sum(r['proposal']!=r['gated'] for r in allg),
                median_ms=st.median(r['ns']/1e6 for r in allg),per_class=per)
    return report

if __name__=='__main__':
    rows=[json.loads(x) for f in sys.argv[2:] for x in open(f)]
    print(json.dumps(score(rows,load_labels(sys.argv[1])),indent=2))
