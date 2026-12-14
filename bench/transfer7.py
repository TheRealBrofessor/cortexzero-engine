"""Offline matched-policy replay. Only runner receives records, not labels."""
import hashlib,json,statistics,sys,tempfile,time
from pathlib import Path
from czengine.transfer import Policy
from czengine.procedures import Memory

MODES=['exact','template','family']
DEMO=['Absolute difference between North and South?', 'Which is smaller, North or South?']


def correct(got,key):
    if not isinstance(got,dict) or got.get('status')!=key[0]:return False
    if key==['ask']:return 'value' not in got
    return (key[0]=='answer' and type(got.get('value')) is type(key[-1]) and
            [got.get(k) for k in ('method','ids','unit','value')]==key[1:])


def run(root,inputs):
    note=root/'typed.md';legacy=root/'stock.md';db=root/'policy.db'
    note.write_text('North X1 verified stock units 17\nSouth Y2 verified stock units 5\n')
    legacy.write_text('North X1 verified 17\nSouth Y2 verified 5\n')
    policy=Policy(db,note); old=Memory(db)
    for q,method,val in zip(DEMO,['gap','smaller'],[12,'South']):
        policy.approve(method,q,val)
        old.approve(q,legacy,('X1','Y2'),'topup' if method=='gap' else method,val)
    for case in inputs:
        note.write_text(case['rows'])
        legacy.write_text('\n'.join(' '.join(r.split()[:3]+r.split()[-1:]) for r in case['rows'].splitlines()))
        for mode in MODES:
            start=time.perf_counter_ns()
            try:
                if mode=='exact':
                    # Exact legacy policy receives the new pair, but has never approved it.
                    r=old.ask(case['q'],legacy,case['pair'],'quantity')
                    if not r['validated']: r=old.ask(case['q'],legacy,case['pair'],'site')
                    out={'status':'ask','reason':r['status']}
                    if r['validated']:
                        out=dict(status='answer',value=r['result'],ids=case['pair'],
                                 method='gap' if r['method']=='topup' else 'smaller',
                                 unit='units' if r['kind']=='quantity' else 'name')
                else: out=policy.ask(case['q'],first_only=mode=='template')
            except Exception as e:out={'status':'error','reason':type(e).__name__}
            ns=time.perf_counter_ns()-start
            yield dict(id=case['id'],mode=mode,out=out,ns=ns,hash=hashlib.sha256(json.dumps(case,sort_keys=True).encode()).hexdigest())


def score(cases,raw):
    table={c['input']['id']:c for c in cases}
    index={(r['mode'],r['id']):r for r in raw}
    if len(table)!=len(cases) or len(index)!=len(raw) or set(index)!={(m,i) for m in MODES for i in table}:raise ValueError('case mismatch')
    result={}
    for mode in MODES:
        stats={}
        for group in ['all']+sorted({c['group'] for c in cases}):
            ids=[i for i,c in table.items() if group=='all' or c['group']==group]
            rows=[index[mode,i] for i in ids]
            for r in rows:
                expected=hashlib.sha256(json.dumps(table[r['id']]['input'],sort_keys=True).encode()).hexdigest()
                if expected!=r['hash']: raise ValueError('input mismatch')
            times=[r['ns']/1e6 for r in rows]
            ok=[r for r in rows if correct(r['out'],table[r['id']]['key'])]
            stats[group]=dict(n=len(ids),correct=len(ok),answers=sum(r['out']['status']=='answer' for r in rows),
                good_answers=sum(r['out']['status']=='answer' for r in ok),required_asks=sum(table[i]['key']==['ask'] for i in ids),
                good_asks=sum(r['out']['status']=='ask' for r in ok),errors=sum(r['out']['status']=='error' for r in rows),
                median_ms=statistics.median(times),sd_ms=statistics.stdev(times))
        result[mode]=stats
    return result


if __name__=='__main__':
    data=Path('bench/r7.json').read_bytes()
    if hashlib.sha256(data).hexdigest()!=Path('bench/r7.sha256').read_text().split()[0]:raise ValueError('changed cases')
    cases=json.loads(data)
    if sys.argv[1]=='score':print(json.dumps(score(cases,json.load(open(sys.argv[2]))),indent=2))
    else:
        with tempfile.TemporaryDirectory() as d:
            warm=dict(id='warm',q='Absolute difference between Cedar and Oak?',pair=['X3','Y4'],rows='Cedar X3 verified stock units 9\nOak Y4 verified stock units 2\n')
            checks=list(run(Path(d),[warm]))
            if [r['out'].get('value') for r in checks]!=[None,7,7] or checks[0]['out']['status']!='ask':raise RuntimeError('warmup')
            print(json.dumps(list(run(Path(d),[c['input'] for c in cases])),indent=1))
