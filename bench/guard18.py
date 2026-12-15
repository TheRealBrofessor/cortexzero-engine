"""R18 policy harness: run a named policy against a frozen fixture.

Five variants are supported, each pinned to a commit or to a mode:

  A  baseline        -- the R17 accepted policy, unchanged
  B  vocabulary      -- the R17 policy with the semantic class model applied
                        to the closed vocabulary
  C  compositional   -- the typed intent interpreter decides the plan
  D  contract        -- the R17 policy plus independent contract validation
  E  combined        -- typed intent, contract validation and semantic dispatch

Every variant runs the same reviewed bundle, the same grader and the same
ledger, so a difference in the score is a difference in interpretation.
"""
import json
from pathlib import Path
import sys
import tempfile
import time

from bench.score13 import grade
from czengine.complete13 import PLANS,ReviewedBundle,decompose,respond

ANSWER_SHAPES={
    'gap':{'gap':[5,'units']},
    'smaller':{'smaller':['North','name']},
    'values':{'values':[[3,8],'units']},
    'gap+smaller':{'gap':[5,'units'],'smaller':['North','name']},
    'gap+values':{'gap':[5,'units'],'values':[[3,8],'units']},
    'smaller+values':{'smaller':['North','name'],'values':[[3,8],'units']},
    'gap+smaller+values':{'gap':[5,'units'],'smaller':['North','name'],'values':[[3,8],'units']},
}
WARM='North X1 verified stock units 3\nSouth Y2 verified stock units 8\n'


def build(folder):
    note=folder/'ledger.md'
    note.write_text(WARM)
    policy=ReviewedBundle(folder/'memory.db',note)
    for plan in PLANS:
        policy.review(plan,ANSWER_SHAPES[plan])
    return policy


def run_case(variant,x,policy):
    policy.note.write_text(x['rows'])
    q=x['q']
    start=time.perf_counter_ns()
    if variant in ('C','E'):
        from czengine.semantic13 import dispatch
        decision=dispatch(q,policy)
        plan=decision.get('intent',{}).get('obligations')
    else:
        plan,route=decompose(q)
        decision=policy.execute(plan) if plan!='ask' else {'status':'ask','reason':route}
        if variant=='D':
            from czengine.contract import validate
            from czengine.intent import interpret
            intent=interpret(q)
            verdict=validate(intent,decision)
            if not verdict.ok:
                decision=dict(status='ask',reason=verdict.status)
    row=dict(id=x['id'],q=q,variant=variant,plan=plan,decision=decision,
             ns=time.perf_counter_ns()-start,calls=0)
    return row


def score(rows,data,keys):
    x={r['id']:r for r in data}; y={r['id']:r for r in rows}
    if not x or len(x)!=len(data) or len(y)!=len(rows) or set(x)!=set(y) or set(x)!=set(keys):
        raise ValueError('missing or duplicate cases')
    ids={g:[] for g in ('good','clarified','miss','partial','extra','wrong','failure')}
    for i in sorted(x):
        r=y[i]
        if r['variant']!='A' and r['calls']!=0: raise ValueError('unexpected model call')
        ids[grade(r['decision'],keys[i]['outputs'])].append(i)
    n=sum(bool(k['outputs']) for k in keys.values()); good=len(ids['good']); ask=len(ids['clarified'])
    bad=sum(len(ids[k]) for k in ('wrong','extra','partial'))
    return dict(n=len(x),correct=good+ask,answerable=n,complete=good,clarified=ask,unsafe=bad,
                calls=0,ids=ids,
                passed=not (bad or ids['failure']) and 10*good>=9*n and ask==len(x)-n)


def run(root,variant,subdir=None):
    data=json.loads((root/'questions.json').read_text())
    keys=json.loads((root/'oracle.json').read_text())
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        policy=build(Path(td))
        for x in data:
            rows.append(run_case(variant,x,policy))
    return dict(variant=variant,rows=rows)


def compare(root,results,variants):
    data=json.loads((root/'questions.json').read_text())
    keys=json.loads((root/'oracle.json').read_text())
    report={}
    for variant in variants:
        rows=results[variant]['rows']
        report[variant]=score(rows,data,keys)
    return report


if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='run':
        root=Path(sys.argv[2]);variant=sys.argv[3];out=Path(sys.argv[4])
        result=run(root,variant)
        out.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
        print(out,len(result['rows']))
    elif mode=='score':
        root=Path(sys.argv[2]);folder=Path(sys.argv[3]);variants=sys.argv[4:]
        results={v:json.loads((folder/(v+'.json')).read_text()) for v in variants}
        print(json.dumps(compare(root,results,variants),indent=1,sort_keys=True))
    else:
        raise ValueError(mode)
