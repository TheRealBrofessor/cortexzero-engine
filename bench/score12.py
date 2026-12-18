"""R12: score separately, replay each proposal and re-evaluate the typed result."""
import json
from pathlib import Path
import statistics
import sys
import tempfile

from bench.diag9 import decode, request
from bench.intent8 import execute, OPS
from bench.measure11 import EXAMPLES_PROMPT
from bench.result10 import grade
from bench.select12 import route, OFFLINE, LIVE, ERRORS
from bench.trial12 import setup, digest, ROOT, schedule, ablate


def dist(rows):
    xs = sorted(r['ns']/1e6 for r in rows)
    if not xs:
        return None
    return {'n':len(xs),'median':statistics.median(xs),'sd':statistics.stdev(xs) if len(xs)>1 else None,
            'p95':xs[(95*len(xs)-1)//100], 'total':sum(xs)}


def summarize(rows, keys):
    if not keys or len(rows)!=len(keys) or {r['id'] for r in rows}!=set(keys):
        raise ValueError('duplicate or incomplete')
    def right(r):
        return grade(r['decision'],keys[r['id']])
    def answerable(r):
        return keys[r['id']]!=['ask']
    answers = [r for r in rows if r['decision']['status']=='answer']
    asks = [r for r in rows if r['decision']['status']=='ask']
    wrong = sorted(r['id'] for r in answers if not right(r))
    failed = sorted(r['id'] for r in rows if r['decision']['status'] in ERRORS)
    if len(asks)+len(answers)+len(failed)!=len(rows):
        raise ValueError('unexpected disposition')
    missed = sorted(r['id'] for r in asks if answerable(r))
    good = sum(map(right,answers))
    n = sum(map(answerable,rows))
    necessary = sum(map(right,asks))
    return dict(n=len(rows),correct=good+necessary,good=good,returned=len(answers),answerable=n,
                coverage=sum(map(answerable,answers)),wrong=wrong,missed=missed,asks=len(asks),
                necessary=necessary,failures=failed,calls=sum(r['calls'] for r in rows),
                via_model_good=sum(r['calls'] and right(r) for r in answers),
                model_ms=sum(r['model_ns'] for r in rows)/1e6,ms=dist(rows),answer_ms=dist(answers),
                by_class={op:sum(right(r) for r in rows if (keys[r['id']]+['ask'])[1]==op) for op in OPS},
                **{'pass':not wrong and not failed and good*10>=n*9 and necessary==len(rows)-n})


def score(files,rev):
    hashes = json.loads((ROOT/'hashes12.json').read_text())
    def checked(name):
        raw = (ROOT/name).read_bytes()
        if digest(raw)!=hashes[name]:
            raise ValueError('changed '+name)
        return json.loads(raw)
    inputs = checked('inputs12.json')
    keys = checked('keys12.json')
    checked('source12.json')
    if len(inputs)!=60 or {x['id'] for x in inputs}!=set(keys) or len(keys)!=60:
        raise ValueError('case identity')
    out = {}; passed = {}
    for path,arms in zip(files,(OFFLINE,LIVE),strict=True):
        rows = list(map(json.loads,Path(path).read_text().splitlines()))
        with tempfile.TemporaryDirectory() as td:
            policy = setup(Path(td))
            for r,(arm,x) in zip(rows,schedule(inputs,arms),strict=True):
                if (r['rev'],r['inputs'],r['arm'],r['id'],r['q'],r['ledger'])!=(
                    rev,hashes['inputs12.json'],arm,x['id'],x['q'],digest(x['rows'].encode())):
                    raise ValueError('wrong run, order or prompt')
                def call():
                    if r['request']!=request(EXAMPLES_PROMPT+x['q'],OPS):
                        raise ValueError('wrong prompt')
                    p = r['error'] if 'error' in r else decode(r,'examples')
                    if 'raw' in r and r['raw'].get('model')!='CZ-LFM':
                        raise ValueError('unknown model')
                    if p!=r['proposal']:
                        raise ValueError('wrong proposal')
                    return p
                op,calls = route(arm,x['q'],call)
                if (op,calls,calls)!=(r['op'],r['calls'],int('request' in r)) or not 0<=r['model_ns']<=r['ns']:
                    raise ValueError('bad routing metadata')
                policy.note.write_text(x['rows'])
                if json.dumps(execute(policy,op),sort_keys=True)!=json.dumps(r['decision'],sort_keys=True):
                    raise ValueError('bad decision')
                if arm=='model' and r['ablation']!=ablate(policy,x['q'],r['proposal']):
                    raise ValueError('bad replay')
        for arm in arms:
            group = [r for r in rows if r['arm']==arm]
            out[arm] = summarize(group,keys)
            passed[arm] = {r['id'] for r in group if grade(r['decision'],keys[r['id']])}
    for name in ('raw','model-v2'):
        group = [dict(r,decision=r['ablation'][name]) for r in rows if r['arm']=='model']
        stats = summarize(group,keys)
        for field in ('ms','answer_ms','calls','model_ms','via_model_good'):
            del stats[field]
        out[name] = stats
        passed[name] = {r['id'] for r in group if grade(r['decision'],keys[r['id']])}
    for arm,s in out.items():
        s.update(gains=sorted(passed[arm]-passed['concept-v2']),losses=sorted(passed['concept-v2']-passed[arm]))
    return out


if __name__=='__main__':
    print(json.dumps(score(sys.argv[2:],sys.argv[1]),indent=2,sort_keys=True))
