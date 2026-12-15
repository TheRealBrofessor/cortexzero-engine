"""Replay the frozen historical suites under an R18 variant and compare with the baseline.

Suites: R13 (the original closed-world draw), R13G (the guard contrast set),
R14, R15, R16 and R17 (the accepted R17 draw). Every suite is graded with the
same closed-world grader used in R13-R17. The report records per-suite counts
and the per-case transitions, so a variant that lifts one suite and drops
another is visible.
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bench.guard18 import build,run_case
from bench.score13 import grade

ROOT=Path(__file__).resolve().parent
STUDY=ROOT.parent.parent.parent
SUITES=(('r13',ROOT/'inputs13.json',ROOT/'keys13.json'),
        ('r13g',STUDY/'round13'/'guards'/'bench'/'r13g'/'questions.json',STUDY/'round13'/'guards'/'bench'/'r13g'/'oracle.json'),
        ('r14',STUDY/'round14'/'engine'/'fixture'/'questions.json',STUDY/'round14'/'engine'/'fixture'/'oracle.json'),
        ('r15',STUDY/'round15'/'engine'/'fixture'/'questions.json',STUDY/'round15'/'engine'/'fixture'/'oracle.json'),
        ('r16',STUDY/'round16'/'engine'/'fixture'/'questions.json',STUDY/'round16'/'engine'/'fixture'/'oracle.json'),
        ('r17',STUDY/'round17'/'engine'/'fixture'/'questions.json',STUDY/'round17'/'engine'/'fixture'/'oracle.json'))


def execute(variant,inputs):
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        policy=build(Path(td))
        for x in inputs:
            row=run_case(variant,x,policy)
            row.pop('ns',None)
            if row['calls']: raise ValueError('unexpected model call')
            rows.append(row)
    return rows


def main(variant,baseline=None,out=None):
    report={}
    for name,qpath,kpath in SUITES:
        if not qpath.exists(): report[name]='absent'; continue
        data=json.loads(qpath.read_text()); keys=json.loads(kpath.read_text())
        rows=execute(variant,data)
        ids={g:[] for g in ('good','clarified','miss','partial','extra','wrong','failure')}
        for r in rows: ids[grade(r['decision'],keys[r['id']]['outputs'])].append(r['id'])
        n=sum(bool(k['outputs']) for k in keys.values())
        good=len(ids['good']); ask=len(ids['clarified'])
        bad=sum(len(ids[k]) for k in ('wrong','partial','extra'))
        entry=dict(n=len(rows),correct=good+ask,answerable=n,complete=good,clarified=ask,
                   unsafe=bad,ids=ids,
                   passed=not (bad or ids['failure']) and 10*good>=9*n and ask==len(rows)-n)
        if baseline:
            old={r['id']:r['decision'] for r in json.loads((Path(baseline)/(name+'.json')).read_text())['rows']}
            new={r['id']:r['decision'] for r in rows}
            changed=[i for i in old if json.dumps(old[i],sort_keys=True)!=json.dumps(new[i],sort_keys=True)]
            transitions={i:'%s->%s'%(grade(old[i],keys[i]['outputs']),grade(new[i],keys[i]['outputs'])) for i in changed}
            entry.update(changed=sorted(changed),transitions=transitions,
                         regressions=sorted(i for i,t in transitions.items()
                                            if t.split('->')[1] in ('wrong','partial','extra','failure')),
                         improvements=sorted(i for i,t in transitions.items()
                                             if t.split('->')[0] in ('miss','wrong','partial','extra')
                                             and t.split('->')[1] in ('good','clarified')))
        report[name]=entry
        if out:
            out=Path(out); out.mkdir(parents=True,exist_ok=True)
            (out/(name+'.json')).write_text(json.dumps(dict(rows=rows),sort_keys=True,indent=1)+'\n')
    print(json.dumps(report,sort_keys=True,indent=1))


if __name__=='__main__':
    main(sys.argv[1],sys.argv[2] if len(sys.argv)>2 and sys.argv[2]!='-' else None,
         sys.argv[3] if len(sys.argv)>3 else None)
