"""R18 novelty gate: executable, runs before scoring, rejects contaminated draws.

Six checks, all thresholds predeclared in bench/PROTOCOL18.md:
  1 exact normalized duplicates of any reference prompt
  2 an exact duplicate inside a stratum the round's variants target
  3 near-duplicates (normalized similarity >= 0.90) above 10% of the draw
  4 shared normalized 4-gram opening above 5% of the draw
  5 within-stratum overlap above 25%
  6 any stratum above 40% of the draw

Every digest is computed locally from the delivered file. An author-reported
digest is never trusted.
"""
import ast
from difflib import SequenceMatcher
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parent
ROLES={'north':'aa','south':'bb','red':'aa','blue':'bb'}
TARGETED={'gap','smaller','smaller-gap','inverted'}
CONCENTRATION_MIN_DRAW=40


def normalize(text):
    """Entity-independent template: placeholders and concrete names become roles."""
    q=text.replace('{A}','aa').replace('{B}','bb').casefold()
    return ' '.join(ROLES.get(t,t) for t in re.findall('[a-z0-9]+',q))


def opening4(form):
    words=form.split()
    return ' '.join(words[:4]) if len(words)>=4 else form


def _read_json(path):
    data=json.loads(Path(path).read_text())
    if isinstance(data,dict): data=list(data.values())
    return data


CURATED=Path(__file__).resolve().parent.parent.parent/'refs'/'reference_pool18.json'


def reference_pool(extra_dirs=()):
    """Every historical prompt: draws, rejected draws, contrasts, demos, training, unit tests.

    The curated pool at refs/reference_pool18.json is authoritative when present:
    it was built from every historical draw, rejected draw, contrast set, training
    phrase and unit-test literal in the study directory. The local scan below
    supplements it when the curated file is absent.
    """
    pool={}
    if CURATED.exists():
        for form,sources in json.loads(CURATED.read_text()).items():
            pool[form]=set(sources)
        return pool
    def add(source,text):
        if not isinstance(text,str) or not text.strip(): return
        pool.setdefault(normalize(text),set()).add(source)
    for path in list(ROOT.glob('*.json'))+list(ROOT.glob('*/*.json'))+list(ROOT.glob('*/*/*.json')):
        name=path.name
        if name.startswith(('hashes','gate_log','MANIFEST','decisions','audit','score','keys')): continue
        try: data=json.loads(path.read_text())
        except Exception: continue
        stack=[data]
        while stack:
            item=stack.pop()
            if isinstance(item,dict):
                if isinstance(item.get('q'),str): add(name,item['q'])
                spec=item.get('input')
                if isinstance(spec,dict) and isinstance(spec.get('q'),str): add(name,spec['q'])
                for value in item.values(): stack.append(value)
            elif isinstance(item,list):
                for value in item:
                    if isinstance(value,str): add(name,value)
                    else: stack.append(value)
    for path in list(ROOT.glob('tests/*.py'))+list(ROOT.parent.glob('tests/*.py')):
        try: tree=ast.parse(path.read_text())
        except Exception: continue
        for node in ast.walk(tree):
            if isinstance(node,ast.Constant) and isinstance(node.value,str):
                norm=normalize(node.value)
                if {'aa','bb'}<=set(norm.split()): add('unit-test:'+path.name,node.value)
    for folder in extra_dirs:
        for path in Path(folder).glob('*.json'):
            try: data=json.loads(path.read_text())
            except Exception: continue
            stack=[data]
            while stack:
                item=stack.pop()
                if isinstance(item,dict):
                    if isinstance(item.get('q'),str): add('draw:'+path.name,item['q'])
                    for value in item.values(): stack.append(value)
                elif isinstance(item,list):
                    for value in item:
                        if isinstance(value,str): add('draw:'+path.name,value)
                        else: stack.append(value)
    return pool


def analyze(items,pool,primary=True):
    """Return a report dict; 'reasons' is empty when the draw passes."""
    reasons=[]; exact=[]; near=[]; opening=defaultdict(list); by_stratum=defaultdict(list)
    for item in items:
        form=normalize(item['q'])
        stratum=item.get('kind','unknown')
        by_stratum[stratum].append(item)
        if form in pool:
            exact.append(dict(id=item['id'],kind=stratum,form=form,sources=sorted(pool[form])))
        else:
            best=(0.0,None)
            for other in pool:
                ratio=SequenceMatcher(None,form,other).ratio()
                if ratio>best[0]: best=(ratio,other)
            if best[0]>=0.90:
                near.append(dict(id=item['id'],kind=stratum,form=form,ratio=round(best[0],4),
                                 prior=best[1],sources=sorted(pool[best[1]])))
        opening[opening4(form)].append(item['id'])
    n=len(items)
    if exact:
        reasons.append(f'exact normalized duplicates: {len(exact)} (primary draw requires 0)')
        for x in exact:
            if x['kind'] in TARGETED:
                reasons.append(f"exact duplicate {x['id']} inside targeted stratum {x['kind']}")
    if near and len(near)/max(1,n)>0.10:
        reasons.append(f'near-duplicates {len(near)}/{n} above 10%')
    repeat_openings=[k for k,v in opening.items() if len(v)>1]
    distinct_openings=len({opening4(normalize(i['q'])) for i in items})
    if distinct_openings and len(repeat_openings)/distinct_openings>0.05:
        reasons.append(f'shared 4-gram openings {len(repeat_openings)} above 5%')
    for stratum,group in by_stratum.items():
        hits=[x for x in exact+near if x['kind']==stratum]
        if group and len(hits)/len(group)>0.25:
            reasons.append(f'stratum {stratum} overlap {len(hits)}/{len(group)} above 25%')
    if n>=CONCENTRATION_MIN_DRAW:
        for stratum,group in by_stratum.items():
            if group and len(group)/n>0.40:
                reasons.append(f'stratum {stratum} holds {len(group)}/{n} of the draw, above 40%')
    return dict(n=n,exact=exact,near=near,repeats=len(repeat_openings),reasons=reasons,
                passed=not reasons,strata={k:len(v) for k,v in sorted(by_stratum.items())})


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_file(path,primary=True,extra_dirs=()):
    """Gate a delivered draw file. Returns (report, digest). Exits non-zero on rejection."""
    data=json.loads(Path(path).read_text())
    if isinstance(data,dict): data=list(data.values())
    pool=reference_pool(extra_dirs)
    report=analyze(data,pool,primary=primary)
    report['digest']=digest(path)
    report['reference_prompts']=len(pool)
    return report


if __name__=='__main__':
    path=sys.argv[1]; primary=(len(sys.argv)<3 or sys.argv[2]!='development')
    extra=[Path(p) for p in sys.argv[3:]]
    rep=check_file(path,primary=primary,extra_dirs=extra)
    print(json.dumps(rep,indent=1,sort_keys=True))
    if not rep['passed']:
        sys.exit(2)
