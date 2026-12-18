"""Compare the baseline and the semantic layer on the clarification strata."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bench.score13 import grade
from czengine.complete13 import decompose

root=Path(sys.argv[1]);folder=Path(sys.argv[2])
questions={x['id']:x for x in json.loads((root/'questions.json').read_text())}
oracle=json.loads((root/'oracle.json').read_text())
A={r['id']:r['decision'] for r in json.loads((folder/'A.json').read_text())['rows']}
C={r['id']:r['decision'] for r in json.loads((folder/'C.json').read_text())['rows']}
for i in sorted(oracle):
    if oracle[i]['suite'] not in ('output-choice','polar','unsupported'): continue
    q=questions[i]['q']
    plan,route=decompose(q)
    print(i,oracle[i]['suite'])
    print('   q:',q)
    print('   baseline:',A[i].get('status'),list(A[i].get('outputs',{})),'| decompose plan',plan,'route',route)
    print('   semantic:',C[i].get('status'),list(C[i].get('outputs',{})))
