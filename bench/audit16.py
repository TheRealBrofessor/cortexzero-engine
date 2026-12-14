"""Independent recomputation of R16 scores; imports no scorer from the study."""
import json,sys
from collections import Counter
from pathlib import Path

def grade(decision,expected):
    status=decision.get('status')
    if status=='ask':
        if 'outputs' in decision or 'value' in decision: return 'wrong'
        return 'miss' if expected else 'clarified'
    if status!='answer': return 'failure'
    got=decision.get('outputs')
    if not expected or decision.get('ids')!=['X1','Y2'] or not isinstance(got,dict): return 'wrong'
    if set(got)<set(expected): return 'partial'
    if set(got)>set(expected): return 'extra'
    return 'good' if json.dumps(got,sort_keys=True)==json.dumps(expected,sort_keys=True) else 'wrong'

def main(root,folder,policies):
    root=Path(root);folder=Path(folder)
    import hashlib
    hashes=json.loads((root/'hashes.json').read_text())
    for name in ('source.json','questions.json','oracle.json','overlap.json'):
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==hashes[name],name
    questions=json.loads((root/'questions.json').read_text())
    oracle=json.loads((root/'oracle.json').read_text())
    overlap=json.loads((root/'overlap.json').read_text())
    dev=set()
    dpath=root/'development_repeats.json'
    if dpath.exists(): dev=set(json.loads(dpath.read_text()))
    fresh=set(oracle)-{x['id'] for x in overlap if x['exact']}-dev
    assert len(questions)==48==len(oracle)==len(overlap)
    out={}
    for policy in policies:
        rows=json.loads((folder/(policy+'.json')).read_text())['rows']
        assert len(rows)==48 and {r['id'] for r in rows}==set(oracle)
        for r in rows:
            assert r['arm']=='local' and r['calls']==0 and r['model_ns']==0
            q=next(x for x in questions if x['id']==r['id'])
            assert r['q']==q['q']
        res={}
        for label,ids in (('all',set(oracle)),('no_repeats',set(oracle)-{x['id'] for x in overlap if x['exact']}),
                          ('fresh',fresh)):
            counts=Counter(grade(r['decision'],oracle[r['id']]['outputs'])
                           for r in rows if r['id'] in ids)
            n=sum(bool(oracle[i]['outputs']) for i in ids)
            good=counts['good']; ask=counts['clarified']
            bad=counts['wrong']+counts['partial']+counts['extra']
            res[label]=dict(n=len(ids),correct=good+ask,complete=good,clarified=ask,unsafe=bad,
                            answerable=n,miss=counts['miss'],failure=counts['failure'],
                            passed=not bad and not counts['failure'] and 10*good>=9*n
                                   and ask==len(ids)-n)
        out[policy]=res
    print(json.dumps(out,indent=1,sort_keys=True))

if __name__=='__main__': main(sys.argv[1],sys.argv[2],sys.argv[3:])
