"""Show the unsafe rows of a variant across a named historical suite."""
import json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bench.guard18 import run_case,build
from bench.score13 import grade
from czengine.complete13 import decompose
from czengine.intent import interpret

ROOT=Path(__file__).resolve().parent
STUDY=ROOT.parent.parent.parent
SUITES={'r14':(STUDY/'round14'/'engine'/'fixture'/'questions.json',STUDY/'round14'/'engine'/'fixture'/'oracle.json'),
        'r15':(STUDY/'round15'/'engine'/'fixture'/'questions.json',STUDY/'round15'/'engine'/'fixture'/'oracle.json'),
        'r16':(STUDY/'round16'/'engine'/'fixture'/'questions.json',STUDY/'round16'/'engine'/'fixture'/'oracle.json'),
        'r17':(STUDY/'round17'/'engine'/'fixture'/'questions.json',STUDY/'round17'/'engine'/'fixture'/'oracle.json')}

if __name__=='__main__':
    variant=sys.argv[1];suite=sys.argv[2]
    qpath,kpath=SUITES[suite]
    data=json.loads(qpath.read_text());keys=json.loads(kpath.read_text())
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        policy=build(Path(td))
        for x in data: rows.append(run_case(variant,x,policy))
    for r in rows:
        g=grade(r['decision'],keys[r['id']]['outputs'])
        if g in ('wrong','partial','extra'):
            i=interpret(r['q'])
            print(r['id'],g,'|',r['q'])
            print('    got',sorted(r['decision'].get('outputs',{})),'exp',sorted(keys[r['id']]['outputs']),
                  '| intent',sorted(i.requested),i.status,'| base plan',decompose(r['q'])[0])
