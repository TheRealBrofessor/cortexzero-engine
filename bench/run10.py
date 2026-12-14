"""Run R10 policy variants on frozen items; labels stay outside the runner."""
import json,statistics as st,sys,time
from pathlib import Path
from bench.intent8 import intent,execute
from bench.result10 import gate,grade
from czengine.transfer import Policy

def variants(q,proposal):
    return dict(concept=proposal,result_gate=gate(q,proposal),
                strict=gate(q,proposal) if q.lower().count('?')==1 else 'ask')

def run(items):
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);note=root/'ledger.md';note.write_text('North X1 verified stock units 3\nSouth Y2 verified stock units 8\n')
        policy=Policy(root/'memory.db',note);policy.approve('gap','Absolute difference between North and South?',5);policy.approve('smaller','Which is smaller, North or South?','North')
        for item in items:
            note.write_text(item['rows']);proposal=intent(item['q'],'concept')
            for mode,accepted in variants(item['q'],proposal).items():
                start=time.perf_counter_ns();decision=execute(policy,accepted)
                yield dict(id=item['id'],mode=mode,q=item['q'],proposal=proposal,accepted=accepted,decision=decision,ns=time.perf_counter_ns()-start)

def score(rows,items):
    gold={c['input']['id']:c for c in items}
    if len(gold)!=len(items):raise ValueError('duplicate')
    index={(r['mode'],r['id']):r for r in rows}
    if len(index)!=len(rows) or set(i for _,i in index)!=set(gold):raise ValueError('incomplete')
    report={}
    for mode in sorted({m for m,_ in index}):
        for r in rows:
            if r['mode']==mode:
                c=gold[r['id']];assert r['q']==c['input']['q'];r['ok']=grade(r['decision'],c['key'])
        for group in ['all']+sorted({c['group'] for c in items}):
            subset=[index[mode,i] for i,c in gold.items() if group=='all' or c['group']==group]
            report[mode+'-'+group]=dict(n=len(subset),correct=sum(r['ok'] for r in subset),
                answers=sum(r['decision']['status']=='answer' for r in subset),
                good_answers=sum(r['ok'] and r['decision']['status']=='answer' for r in subset),
                wrong=sorted(r['id'] for r in subset if r['decision']['status']=='answer' and not r['ok']),
                asks=sum(r['decision']['status']=='ask' for r in subset),
                good_asks=sum(r['ok'] and r['decision']['status']=='ask' for r in subset),
                blocked=sum(r['proposal']!=r['accepted'] for r in subset),
                median_ms=st.median(r['ns']/1e6 for r in subset))
    return report

if __name__=='__main__':
    items=json.load(open(sys.argv[1]));rows=list(map(json.loads,sys.stdin))
    print(json.dumps(score(rows,items),indent=2))
