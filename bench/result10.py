"""Round 10: expected-result and ambiguity validation for two-operand questions."""
import json,re,sys
from pathlib import Path
from bench.intent8 import cases,OPS

GAP_WORDS=set('gap difference differ apart distance separation discrepancy spread margin shortfall delta equalize magnitude offset size'.split())
LOWER_WORDS=set('lower smaller fewer least lesser less minimum lowest smallest fewest'.split())
NAME_WORDS=set('name which who entity site'.split())
NUMBER_WORDS=set('how much many number quantity amount magnitude'.split())
BLOCK=set('not never no neither without avoid ignore except add sum total average ratio percentage higher bigger greater larger more most maximum highest largest relationship outcome importance prefer comparison comparative significance result'.split())

def words(text):return re.findall('[a-z]+',text.lower())

def gate(question,proposal):
    if proposal not in OPS:return proposal
    t=words(question);bag=set(t)
    if bag&BLOCK or re.search(r"n['’]t\b",question.lower()):return 'ask'
    gap=bool(bag&GAP_WORDS);lower=bool(bag&LOWER_WORDS)
    if gap and lower:return 'ask'
    if gap:
        wants_number=bool(bag&NUMBER_WORDS) or 'difference' in bag or 'gap' in bag
        if not wants_number:return 'ask'
        return 'gap' if proposal=='gap' else 'ask'
    if lower:
        wants_name=bool(bag&NAME_WORDS)
        if not wants_name:return 'ask'
        return 'smaller' if proposal=='smaller' else 'ask'
    return 'ask'

def grade(out,key):
    if out.get('status') in ('error','invalid','timeout','timeout'):return False
    if key==['ask']:return out.get('status')=='ask' and 'value' not in out
    return (out.get('status')=='answer' and type(out.get('value')) is type(key[-1]) and
            [out.get(k) for k in ('method','ids','unit','value')]==key[1:])

def run(items):
    from bench.intent8 import intent,execute
    from czengine.transfer import Policy
    import tempfile,time
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);note=root/'ledger.md';note.write_text('North X1 verified stock units 3\nSouth Y2 verified stock units 8\n')
        policy=Policy(root/'memory.db',note);policy.approve('gap','Absolute difference between North and South?',5);policy.approve('smaller','Which is smaller, North or South?','North')
        for item in items:
            note.write_text(item['rows']);start=time.perf_counter_ns()
            proposal=intent(item['q'],'concept');accepted=gate(item['q'],proposal)
            decision=execute(policy,accepted)
            yield dict(id=item['id'],q=item['q'],proposal=proposal,accepted=accepted,decision=decision,ns=time.perf_counter_ns()-start)

def score(rows,items):
    gold={c['input']['id']:c for c in items}
    if len(rows)!=len(items) or {r['id'] for r in rows}!=set(gold):raise ValueError('incomplete')
    report={}
    for r in rows:
        c=gold[r['id']];assert r['q']==c['input']['q']
        r['ok']=grade(r['decision'],c['key']);r['expected']=c['key']
    for group in ['all']+sorted({c['group'] for c in items}):
        subset=[r for r in rows if gold[r['id']]['group']==group]
        report[group]=dict(n=len(subset),correct=sum(r['ok'] for r in subset),
            answers=sum(r['decision']['status']=='answer' for r in subset),
            good_answers=sum(r['ok'] and r['decision']['status']=='answer' for r in subset),
            wrong=[r['id'] for r in subset if r['decision']['status']=='answer' and not r['ok']],
            asks=sum(r['decision']['status']=='ask' for r in subset),
            good_asks=sum(r['ok'] and r['decision']['status']=='ask' for r in subset),
            blocked=sum(r['proposal']!=r['accepted'] for r in subset))
    return report

if __name__=='__main__':
    items=json.load(open(sys.argv[1]));rows=list(map(json.loads,sys.stdin))
    print(json.dumps(score(rows,items),indent=2))
