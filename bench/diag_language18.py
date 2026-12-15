"""Diagnostic only: how does the semantic layer handle language the baseline refused?

This is NOT validation. The prompts come from draws that were rejected by the
novelty gate or from the R17 development data, so any number produced here is
development evidence about mechanism, never evidence of generalisation. It
exists to answer one question: does the semantic layer accept language for
structural reasons, or only for the words the author happened to use?
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bench.score13 import grade
from czengine.complete13 import decompose
from czengine.intent import interpret

ROOT=Path(__file__).resolve().parent
STUDY=ROOT.parent.parent.parent


def suites():
    out=[]
    for label,qpath,kpath in (
            ('r16',STUDY/'round16'/'engine'/'fixture'/'questions.json',STUDY/'round16'/'engine'/'fixture'/'oracle.json'),
            ('r17',STUDY/'round17'/'engine'/'fixture'/'questions.json',STUDY/'round17'/'engine'/'fixture'/'oracle.json')):
        if qpath.exists():
            out.append((label,json.loads(qpath.read_text()),json.loads(kpath.read_text())))
    return out


def main():
    for label,data,keys in suites():
        base=Counter(); sem=Counter(); gained=[]; lost=[]
        for x in data:
            expected=keys[x['id']]['outputs']
            plan,route=decompose(x['q'])
            base_plan = 'ask' if plan=='ask' else plan
            i=interpret(x['q'])
            sem_plan = 'ask' if i.status!='understood' else '+'.join(
                o.kind for o in i.obligations if o.kind in ('gap','smaller','values'))
            base[base_plan]+=1; sem[sem_plan]+=1
            if base_plan=='ask' and sem_plan!='ask': gained.append((x['id'],x['q'],sem_plan))
            if base_plan!='ask' and sem_plan=='ask': lost.append((x['id'],x['q'],base_plan))
        print('===',label,'baseline plans',dict(base))
        print('   semantic plans',dict(sem))
        print('   baseline refused, semantic answers:',len(gained))
        for g in gained[:12]: print('     ',g[0],'|',g[1],'->',g[2])
        print('   baseline answers, semantic refuses:',len(lost))
        for l in lost[:12]: print('     ',l[0],'|',l[1],'was',l[2])


if __name__=='__main__': main()
