"""Replay the frozen historical suites under an R18 variant and compare with the baseline.

Each suite is graded with the same closed-world grader used in R13-R17. The
report records the per-suite counts, the transitions by case ID and the gate
outcome, so a variant that lifts one suite and drops another is visible.
"""
import json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bench.guard18 import run_case,build
from bench.score13 import grade

ROOT=Path(__file__).resolve().parent
STUDY=ROOT.parent.parent.parent
SUITES=(('r13',ROOT/'inputs13.json',ROOT/'keys13.json'),
        ('r14',STUDY/'round14'/'engine'/'fixture'/'questions.json',STUDY/'round14'/'engine'/'fixture'/'oracle.json'),
        ('r15',STUDY/'round15'/'engine'/'fixture'/'questions.json',STUDY/'round15'/'engine'/'fixture'/'oracle.json'),
        ('r16',STUDY/'round16'/'engine'/'fixture'/'questions.json',STUDY/'round16'/'engine'/'fixture'/'oracle.json'),
        ('r17',STUDY/'round17'/'engine'/'fixture'/'questions.json',STUDY/'round17'/'engine'/'fixture'/'oracle.json'))


def run(variant,suite):
    qpath,kpath=suite[1],suite[2]
    if not qpath.exists(): return None
    data=json.loads(qpath.read_text());keys=json.loads(kpath.read_text())
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        policy=build(Path(td))
        for x in data: rows.append(run_case(variant,x,policy))
    ids={g:[] for g in ('good','clarified','miss','partial','extra','wrong','failure')}
    for r in rows: ids[grade(r['decision'],keys[r['id']]['outputs'])].append(r['id'])
    n=sum(bool(k['outputs']) for k in keys.values())
    good=len(ids['good']);ask=len(ids['clarified'])
    bad=sum(len(ids[k]) for k in ('wrong','partial','extra'))
    return dict(variant=variant,n=len(rows),correct=good+ask,complete=good,answerable=n,
                clarified=ask,unsafe=bad,ids=ids,
                passed=not bad and not ids['failure'] and 10*good>=9*n and ask==len(rows)-n)


if __name__=='__main__':
    variant=sys.argv[1];out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    report={}
    for suite in SUITES:
        result=run(variant,suite)
        if result is None: report[suite[0]]='absent';continue
        report[suite[0]]=result
        (out/(suite[0]+'.json')).write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    print(json.dumps({k:({x:v[x] for x in ('correct','complete','clarified','unsafe','passed')} if isinstance(v,dict) else v)
                      for k,v in report.items()},indent=1,sort_keys=True))
