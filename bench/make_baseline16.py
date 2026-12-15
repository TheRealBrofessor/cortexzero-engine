"""Generate the frozen-baseline rows by importing the policy from its own checkout."""
import json,sys,tempfile
from pathlib import Path

target=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(target))
import czengine.complete13 as policy_module
if Path(policy_module.__file__).resolve().parent.parent!=target:
    raise SystemExit('wrong policy module: '+policy_module.__file__)
from bench.study13 import run_case,setup

def execute(inputs):
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        policy=setup(Path(td))
        for x in inputs:
            row=run_case('local',x,policy,None);row.pop('ns')
            if row['calls'] or row['model_ns']: raise ValueError('unexpected call')
            rows.append(row)
    return rows

ROOT=Path(__file__).resolve().parent
for name,qp in (('r15',ROOT/'r15'/'questions.json'),('r14',ROOT/'r14'/'questions.json'),
                ('r13g',ROOT/'r13g'/'questions.json'),('r13',ROOT/'inputs13.json')):
    qs=json.loads(qp.read_text())
    rows=execute(qs)
    (out/(name+'.json')).write_text(json.dumps(dict(rows=rows),sort_keys=True,indent=1)+'\n')
    print(name,len(rows),policy_module.__file__)
