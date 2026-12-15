"""Show the R18 unsafe cases with their prompts, so each mechanism can be read."""
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bench.score13 import grade
from czengine.intent import interpret

root=Path(sys.argv[1]); folder=Path(sys.argv[2]); variant=sys.argv[3]
only=sys.argv[4] if len(sys.argv)>4 else None
questions={x['id']:x for x in json.loads((root/'questions.json').read_text())}
oracle=json.loads((root/'oracle.json').read_text())
rows=json.loads((folder/(variant+'.json')).read_text())['rows']
for r in rows:
    g=grade(r['decision'],oracle[r['id']]['outputs'])
    if g in ('wrong','partial','extra'):
        suite=oracle[r['id']]['suite']
        if only and suite!=only: continue
        i=interpret(questions[r['id']]['q'])
        print(r['id'],suite,g)
        print('   q:',questions[r['id']]['q'])
        print('   expected',oracle[r['id']]['outputs'],'got',r['decision'].get('outputs'))
        print('   intent',i.status,sorted(i.requested),i.intent)
