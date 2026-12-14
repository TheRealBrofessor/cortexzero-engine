"""Replay R14, R13G and R13 under the current policy and compare with a baseline.

Disputed labels are reported separately, never silently rescored: the frozen
fixture stays untouched and both gradings are shown for the affected IDs.
"""
import json,sys,tempfile
from pathlib import Path
from bench.guard15 import score
from bench.study13 import run_case,setup
from bench.score13 import grade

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

def main():
    baseline=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    disputed={}
    dpath=ROOT/'disputed15.json'
    if dpath.exists(): disputed=json.loads(dpath.read_text())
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
            transitions={}; separate={}
            for i in changed:
                exp=keys[i]['outputs']
                a,b=grade(old[i],exp),grade(new[i],exp)
                transitions[i]=f'{a}->{b}'
                if i in disputed:
                    # Score the disputed case under the label its prompt supports.
                    alt=disputed[i].get('prompt_faithful_label')
                    if alt is not None:
                        alt_expected={} if alt=='ask' else {
                            'smaller':{'smaller':exp.get('smaller')},
                            'gap':{'gap':exp.get('gap')},
                            'values':{'values':exp.get('values')}}[alt]
                        separate[i]=dict(frozen=f'{a}->{b}',
                                         prompt_faithful=f'{grade(old[i],alt_expected)}->{grade(new[i],alt_expected)}',
                                         note=disputed[i]['reason'])
            diff=dict(changed=sorted(changed),transitions=transitions,disputed=separate,
                      regressions=sorted(i for i,t in transitions.items()
                                         if t.split('->')[1] in ('wrong','partial','extra','failure')
                                         and i not in separate),
                      improvements=sorted(i for i,t in transitions.items()
                                          if t.split('->')[0] in ('miss','wrong','partial','extra')
                                          and t.split('->')[1] in ('good','clarified')))
        report[name]=dict(correct=res['correct'],complete=res['complete'],answerable=res['answerable'],
                          clarified=res['clarified'],unsafe=res['unsafe'],miss=len(res['ids']['miss']),
                          passed=res['passed'],ids=res['ids'],**diff)
    print(json.dumps(report,sort_keys=True,indent=1))

if __name__=='__main__': main()
