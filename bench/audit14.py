"""Independent recomputation of R14 scores; imports no scorer from the study."""
import json,re,sys
from collections import Counter
from pathlib import Path

def norm(q):
    roles={'north':'aa','south':'bb','red':'aa','blue':'bb'}
    q=q.replace('{A}','aa').replace('{B}','bb').casefold()
    return ' '.join(roles.get(t,t) for t in re.findall('[a-z0-9]+',q))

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

def main(root,folder):
    root=Path(root);folder=Path(folder)
    hashes=json.loads((root/'hashes.json').read_text())
    import hashlib
    for name in ('source.json','questions.json','oracle.json','overlap.json'):
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==hashes[name],name
    questions=json.loads((root/'questions.json').read_text())
    oracle=json.loads((root/'oracle.json').read_text())
    overlap=json.loads((root/'overlap.json').read_text())
    assert len(questions)==48==len(oracle)==len(overlap)
    out={}
    for policy in ('original','roles','guard'):
        rows=json.loads((folder/(policy+'.json')).read_text())['rows']
        assert len(rows)==48 and {r['id'] for r in rows}==set(oracle)
        for r in rows:
            assert r['arm']=='local' and r['calls']==0 and r['model_ns']==0
            q=next(x for x in questions if x['id']==r['id'])
            assert r['q']==q['q']
        res={}
        for label,ids in (('all',set(oracle)),('no_repeats',{x['id'] for x in overlap if not x['exact']})):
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

if __name__=='__main__': main(sys.argv[1],sys.argv[2])
