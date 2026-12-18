"""Show the R18 value-level mismatch cases."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bench.score13 import grade
root=Path(sys.argv[1]);folder=Path(sys.argv[2]);variant=sys.argv[3]
questions={x['id']:x for x in json.loads((root/'questions.json').read_text())}
oracle=json.loads((root/'oracle.json').read_text())
rows=json.loads((folder/(variant+'.json')).read_text())['rows']
for r in rows:
    g=grade(r['decision'],oracle[r['id']]['outputs'])
    if g=='wrong' and set(r['decision'].get('outputs',{}))==set(oracle[r['id']]['outputs']):
        print(r['id'],oracle[r['id']]['suite'])
        print('   q:',questions[r['id']]['q'])
        print('   expected',oracle[r['id']]['outputs'])
        print('   got     ',r['decision'].get('outputs'))
