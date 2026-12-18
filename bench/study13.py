"""Run synthetic inputs only. Model proposes output names, not values."""
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time
from bench.diag9 import request
from bench.trial12 import WARM,digest
from bench.select12 import eligible
from czengine.complete13 import PLANS, ReviewedBundle, decompose, respond

ROOT=Path(__file__).resolve().parent
OFFLINE=('prior','local','enumerate')
LIVE=('selective','confirm')
PROMPT=('Identify ALL requested outputs, never calculate. gap = unsigned difference, smaller = '
        'name of lower entity, values = BOTH original readings. Join requested labels with + '
        'in this order: gap, smaller, values. Any unsupported, unclear, negated or extra task: ask. '
        'How far apart are Red and Blue? -> {"op":"gap"}. '
        'Which has less, Red or Blue? -> {"op":"smaller"}. '
        'List both figures and the gap for Red and Blue. -> {"op":"gap+values"}. '
        'Return only JSON with key op. Request: ')


def setup(folder):
    note=folder/'ledger.md'
    note.write_text(WARM['rows'])
    policy=ReviewedBundle(folder/'memory.db',note)
    answers={'gap':[5,'units'],'smaller':['North','name'],'values':[[3,8],'units']}
    for plan in PLANS:
        policy.review(plan,{k:answers[k] for k in plan.split('+')})
    return policy


def decode_response(raw):
    try:
        c,=raw['choices']
        if raw['model']!='CZ-LFM' or c['finish_reason']!='stop':
            return 'invalid'
        pairs=json.loads(c['message']['content'],object_pairs_hook=tuple)
        if isinstance(pairs,tuple) and len(pairs)==1 and pairs[0][0]=='op' and pairs[0][1] in PLANS+('ask',):
            return pairs[0][1]
    except (KeyError,TypeError,ValueError,IndexError):
        pass
    return 'invalid'


def args(q):
    return request(PROMPT+q,PLANS+('ask',))


def predict(q,b,row):
    if b is None or row['calls']:
        raise RuntimeError('forbidden invocation')
    row.update(request=args(q),calls=1)
    start=time.perf_counter_ns()
    try:
        row['raw']=b.generate(**row['request'])
        op=decode_response(row['raw'])
    except Exception as e:
        row['exception']=type(e).__name__
        op='timeout' if isinstance(e,TimeoutError) else 'error'
    row.update(model_ns=time.perf_counter_ns()-start,proposal=op)
    return op


def apply(arm,q,policy,call):
    if arm=='prior':
        plan=eligible(q)
        return (plan,'prior'), policy.execute(plan) if plan!='ask' else {'status':'ask'}
    if arm not in OFFLINE+LIVE:
        raise ValueError(arm)
    return decompose(q), respond(policy,q,call if arm in LIVE else None,
                                 enumerate_only=arm=='enumerate',confirm_all=arm=='confirm')


def run_case(arm,x,policy,b):
    policy.note.write_text(x['rows'])
    row=dict(id=x['id'],q=x['q'],ledger=digest(x['rows'].encode()),arm=arm,calls=0,model_ns=0)
    start=time.perf_counter_ns()
    meta,out=apply(arm,x['q'],policy,lambda q:predict(q,b,row))
    row.update(ns=time.perf_counter_ns()-start,plan=meta[0],route=meta[1],decision=out)
    return row


def schedule(items,arms):
    jobs=[(arm,x) for x in items for arm in arms]
    random.Random(13005).shuffle(jobs)
    return jobs


def measure(folder,b,block,rev):
    data=(ROOT/'inputs13.json').read_bytes()
    if digest(data)!=json.loads((ROOT/'hashes13.json').read_text())['inputs13.json']:
        raise ValueError('input identity')
    items=json.loads(data)
    if any(set(x)!={'id','q','rows'} for x in items):
        raise ValueError('unexpected inputs')
    with tempfile.TemporaryDirectory() as d,(folder/'raw.jsonl').open('x') as out:
        policy=setup(Path(d))
        warm=run_case('confirm' if b else 'local',WARM,policy,b)
        (folder/'warm.json').write_text(json.dumps(warm))
        if warm['decision'].get('outputs')!={'gap':[5,'units']} or warm['calls']!=int(b is not None):
            raise ValueError('failed warmup')
        for arm,x in schedule(items,LIVE if b else OFFLINE):
            row=run_case(arm,x,policy,b)
            row.update(rev=rev,inputs=digest(data))
            print(json.dumps(row),file=out,flush=True)
            if row['decision']['status'] in ('timeout','error'):
                raise RuntimeError('abort on backend failure')


if __name__=='__main__':
    folder=Path(sys.argv[1]);folder.mkdir(mode=0o700)
    rev=sys.argv[2] if len(sys.argv)>2 else subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    measure(folder,None,0,rev)
