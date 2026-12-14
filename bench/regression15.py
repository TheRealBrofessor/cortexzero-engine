"""Replay R14, R13G and R13 under the current policy and compare with a baseline."""
import json,sys,tempfile
from pathlib import Path
from bench.guard15 import score
from bench.study13 import run_case,setup

ROOT=Path(__file__).resolve().parent

def execute(inputs):
    out=[]
    with tempfile.TemporaryDirectory() as td:
        policy=setup(Path(td))
        for x in inputs:
            row=run_case('local',x,policy,None);row.pop('ns')
            if row['calls'] or row['model_ns']: raise ValueError('unexpected call')
            out.append(row)
    return out

def classify(old,new,expected):
    """Graded transition between two decisions."""
    from bench.score13 import grade
    a=grade(old,expected); b=grade(new,expected)
    return a,b

def main():
    baseline=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    report={}
    suites=[('r14',ROOT/'r14'/'questions.json',ROOT/'r14'/'oracle.json'),
            ('r13g',ROOT/'r13g'/'questions.json',ROOT/'r13g'/'oracle.json'),
            ('r13',ROOT/'inputs13.json',ROOT/'keys13.json')]
    for name,qpath,kpath in suites:
        if not qpath.exists(): report[name]='absent';continue
        qs=json.loads(qpath.read_text());keys=json.loads(kpath.read_text())
        rows=execute(qs)
        (out/(name+'.json')).write_text(json.dumps(dict(rows=rows),sort_keys=True,indent=1)+'\n')
        res=score(rows,qs,keys)
        diff={}
        if (baseline/(name+'.json')).exists():
            old={r['id']:r['decision'] for r in json.loads((baseline/(name+'.json')).read_text())['rows']}
            new={r['id']:r['decision'] for r in rows}
            changed=[i for i in old if json.dumps(old[i],sort_keys=True)!=json.dumps(new[i],sort_keys=True)]
            transitions={}
            for i in changed:
                exp=keys[i]['outputs']
                a,b=classify(old[i],new[i],exp)
                transitions[i]=f'{a}->{b}'
            diff=dict(changed=sorted(changed),transitions=transitions,
                      regressions=sorted(i for i,t in transitions.items() if t.split('->')[1] in ('wrong','partial','extra','failure')),
                      improvements=sorted(i for i,t in transitions.items()
                                          if t.split('->')[0] in ('miss','wrong','partial','extra') and t.split('->')[1] in ('good','clarified')))
        report[name]=dict(correct=res['correct'],complete=res['complete'],answerable=res['answerable'],
                          clarified=res['clarified'],unsafe=res['unsafe'],miss=len(res['ids']['miss']),
                          passed=res['passed'],ids=res['ids'],**diff)
    print(json.dumps(report,sort_keys=True,indent=1))

if __name__=='__main__': main()
