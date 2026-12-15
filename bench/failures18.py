"""Attribute every R18 failure to a mechanism, using the interpreter's own trace."""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bench.score13 import grade
from czengine.intent import interpret

ATTRIBUTES=set('quality price cost preference trust reputation importance relevance risk popularity fairness accuracy confidence'.split())
ARITHMETIC=set('average mean median sum total ratio percentage percent proportion rate factor quotient'.split())
REASONS=set('why reason explanation rationale cause motive grounds justification explain describe'.split())


def mechanism(intent):
    """Name the reason a request was not answered, from the intent itself."""
    if intent.status=='out-of-scope': return 'entity scope'
    if intent.status=='unsupported':
        if intent.polarity=='negated': return 'negation'
        for token in intent.unsupported:
            if token in ('only',): return 'output restriction'
            if token in ('signed',): return 'signed quantity'
            if token in REASONS: return 'reason request'
            if token in ATTRIBUTES: return 'unsupported attribute'
            if token in ARITHMETIC: return 'unsupported arithmetic'
        return 'unsupported request'
    if intent.status=='ambiguous':
        if intent.intent=='choice': return 'output choice'
        if intent.intent=='proposition': return 'polar proposition'
        if 'lower request without name noun' in (intent.reason or ''): return 'lower without name noun'
        if 'difference request without magnitude marker' in (intent.reason or ''): return 'gap without magnitude marker'
        return 'ambiguous'
    return 'answered'


def main(root,folder,variants):
    root=Path(root); folder=Path(folder)
    questions={x['id']:x for x in json.loads((root/'questions.json').read_text())}
    oracle=json.loads((root/'oracle.json').read_text())
    out={}
    for v in variants:
        rows=json.loads((folder/(v+'.json')).read_text())['rows']
        buckets=Counter(); detail=[]
        for r in rows:
            g=grade(r['decision'],oracle[r['id']]['outputs'])
            intent=interpret(questions[r['id']]['q'])
            m='ok' if g in ('good','clarified') else mechanism(intent)
            buckets[(g,m)]+=1
            if g in ('miss','wrong','partial','extra'):
                detail.append(dict(id=r['id'],suite=oracle[r['id']]['suite'],grade=g,mechanism=m,
                                   status=intent.status,intent=intent.intent,
                                   unsupported=list(intent.unsupported),
                                   reason=intent.reason,
                                   expected=sorted(oracle[r['id']]['outputs']),
                                   got=sorted(r['decision'].get('outputs',{}))))
        out[v]=dict(buckets={'%s/%s'%k:c for k,c in sorted(buckets.items())},failures=detail)
    print(json.dumps(out,indent=1,sort_keys=True))


if __name__=='__main__': main(sys.argv[1],sys.argv[2],sys.argv[3:])
