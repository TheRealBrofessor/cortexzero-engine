"""Show the R13 rows where a variant differs from the baseline."""
import json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bench.guard18 import run_case,build
from bench.score13 import grade

if __name__=='__main__':
    variant=sys.argv[1]
    data=json.loads(Path('bench/inputs13.json').read_text())
    keys=json.loads(Path('bench/keys13.json').read_text())
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        policy=build(Path(td))
        for x in data: rows.append(run_case(variant,x,policy))
    from czengine.complete13 import decompose
    from czengine.intent import interpret
    for r in rows:
        g=grade(r['decision'],keys[r['id']]['outputs'])
        if g in ('wrong','partial','extra'):
            i=interpret(r['q'])
            print(r['id'],g,'|',r['q'])
            print('    got',sorted(r['decision'].get('outputs',{})),'exp',sorted(keys[r['id']]['outputs']),
                  '| intent',sorted(i.requested),i.status,'| base plan',decompose(r['q'])[0])
