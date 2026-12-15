"""Score R11 rows against the frozen labels (separate step from measurement)."""
import json,statistics as st,sys
from bench.result10 import grade

VARIANTS=('raw','v1','v2')

def load_labels(path='bench/r11-inst.json'):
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
        for variant in VARIANTS:
            key=variant+'_decision'
            per={}
            for cls in ('gap','smaller','ask'):
                group=[r for r in subset if classify(gold[r['id']]['key'])==cls]
                ans=[r for r in group if r[key]['status']=='answer']
                per[cls]=dict(n=len(group),correct=sum(grade(r[key],gold[r['id']]['key']) for r in group),
                    answers=len(ans),
                    good_answers=sum(grade(r[key],gold[r['id']]['key']) for r in ans),
                    wrong=sorted(r['id'] for r in ans if not grade(r[key],gold[r['id']]['key'])),
                    asks=sum(r[key]['status']=='ask' for r in group),
                    good_asks=sum(r[key]['status']=='ask' and grade(r[key],gold[r['id']]['key']) for r in group),
                    unnecessary_asks=sorted(r['id'] for r in group if r[key]['status']=='ask' and not grade(r[key],gold[r['id']]['key'])))
            allans=[r for r in subset if r[key]['status']=='answer']
            report[arm+'-'+variant]=dict(n=len(subset),correct=sum(grade(r[key],gold[r['id']]['key']) for r in subset),
                answers=len(allans),
                good_answers=sum(grade(r[key],gold[r['id']]['key']) for r in allans),
                wrong=sorted(r['id'] for r in allans if not grade(r[key],gold[r['id']]['key'])),
                asks=sum(r[key]['status']=='ask' for r in subset),
                good_asks=sum(r[key]['status']=='ask' and grade(r[key],gold[r['id']]['key']) for r in subset),
                unnecessary_asks=sorted(r['id'] for r in subset if r[key]['status']=='ask' and not grade(r[key],gold[r['id']]['key'])),
                blocked=sum(r['proposal']!=r['gated_v1'] for r in subset) if variant=='v1' else (sum(r['proposal']!=r['gated_v2'] for r in subset) if variant=='v2' else 0),
                median_ms=st.median(r['ns']/1e6 for r in subset),per_class=per)
    return report

if __name__=='__main__':
    rows=[json.loads(x) for f in sys.argv[2:] for x in open(f)]
    print(json.dumps(score(rows,load_labels(sys.argv[1])),indent=2))
