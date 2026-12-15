"""Independent R18 scorer. Imports no scorer from the study and shares no code.

The grader is written from the output contract alone: an answer is good only
when it carries exactly the requested outputs, the right records, the right
types and the right values. A clarification is correct only when the request
asked for something ambiguous or out of scope and the answer carries no
output at all.
"""
import json
import sys
from collections import Counter
from pathlib import Path


def grade(decision,expected):
    status=decision.get('status')
    if status=='ask':
        if 'outputs' in decision or 'value' in decision: return 'wrong'
        return 'miss' if expected else 'clarified'
    if status!='answer': return 'failure'
    got=decision.get('outputs')
    if not expected or decision.get('ids')!=['X1','Y2'] or not isinstance(got,dict):
        return 'wrong'
    if set(got)<set(expected): return 'partial'
    if set(got)>set(expected): return 'extra'
    return 'good' if json.dumps(got,sort_keys=True)==json.dumps(expected,sort_keys=True) else 'wrong'


def check_types(outputs,expected):
    """Value-level checks the study grader does not make."""
    problems=[]
    for kind,value in outputs.items():
        if kind=='gap':
            if not (isinstance(value,list) and len(value)==2 and isinstance(value[0],int)
                    and isinstance(value[1],str)): problems.append('gap shape')
        elif kind=='smaller':
            if not (isinstance(value,list) and len(value)==2 and isinstance(value[0],str)
                    and isinstance(value[1],str)): problems.append('smaller shape')
        elif kind=='values':
            if not (isinstance(value,list) and len(value)==2 and isinstance(value[0],list)
                    and len(value[0])==2 and all(isinstance(x,int) for x in value[0])
                    and isinstance(value[1],str)): problems.append('values shape')
    return problems


def score(rows,questions,oracle,ids=None):
    selected=set(ids) if ids is not None else set(oracle)
    counts=Counter()
    for r in rows:
        if r['id'] not in selected: continue
        expected=oracle[r['id']]['outputs']
        g=grade(r['decision'],expected)
        counts[g]+=1
        if g=='good' and check_types(r['decision'].get('outputs',{}),expected):
            counts['wrong']+=1; counts['good']-=1
    n=len(selected)
    answerable=sum(bool(oracle[i]['outputs']) for i in selected)
    good=counts['good']; ask=counts['clarified']
    bad=counts['wrong']+counts['partial']+counts['extra']
    return dict(n=n,correct=good+ask,answerable=answerable,complete=good,clarified=ask,
                unsafe=bad,miss=counts['miss'],failure=counts['failure'],
                counts=dict(counts),
                passed=not bad and not counts['failure'] and 10*good>=9*answerable
                       and ask==n-answerable)


def main(root,folder,variants):
    import hashlib
    root=Path(root); folder=Path(folder)
    hashes=json.loads((root/'hashes.json').read_text())
    for name in hashes:
        if (root/name).exists():
            assert hashlib.sha256((root/name).read_bytes()).hexdigest()==hashes[name],name
    questions=json.loads((root/'questions.json').read_text())
    oracle=json.loads((root/'oracle.json').read_text())
    overlap=json.loads((root/'overlap.json').read_text()) if (root/'overlap.json').exists() else []
    exact={x['id'] for x in overlap if x.get('exact')}
    fresh=set(oracle)-exact
    report={}
    for v in variants:
        rows=json.loads((folder/(v+'.json')).read_text())['rows']
        assert len(rows)==len(questions)==len(oracle)
        assert {r['id'] for r in rows}==set(oracle)
        for r in rows:
            assert r['arm']=='local' and r['calls']==0
            q=next(x for x in questions if x['id']==r['id'])
            assert r['q']==q['q']
        report[v]={'all':score(rows,questions,oracle),
                   'no_exact_repeats':score(rows,questions,oracle,set(oracle)-exact),
                   'fresh':score(rows,questions,oracle,fresh)}
    print(json.dumps(report,indent=1,sort_keys=True))
    print('exact repeats:',len(exact),'fresh:',len(fresh),file=sys.stderr)


if __name__=='__main__': main(sys.argv[1],sys.argv[2],sys.argv[3:])
