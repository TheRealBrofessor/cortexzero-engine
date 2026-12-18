"""Run only the frozen synthetic inputs. No answers, IDs or ledgers in model requests."""
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time

from bench.diag9 import decode, request
from bench.gate2 import gate2
from bench.intent8 import execute, OPS
from bench.measure11 import EXAMPLES_PROMPT
from bench.select12 import route, OFFLINE, LIVE
from czengine.transfer import Policy

ROOT = Path(__file__).resolve().parent
WARM = dict(id='warm',q='Absolute difference between North and South?',
            rows='North X1 verified stock units 3\nSouth Y2 verified stock units 8\n')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def setup(folder):
    note = folder/'ledger.md'
    note.write_text(WARM['rows'])
    policy = Policy(folder/'memory.db',note)
    policy.approve('gap',WARM['q'],5)
    policy.approve('smaller','Which is smaller, North or South?','North')
    return policy


def predict(q, b, row):
    row['request'] = request(EXAMPLES_PROMPT+q, OPS)
    t = time.perf_counter_ns()
    try:
        row['raw'] = b.generate(**row['request'])
        if row['raw'].get('model') != 'CZ-LFM':
            return 'invalid'
        return decode(row,'examples')
    except TimeoutError:
        row['error'] = 'timeout'
    except (KeyError, TypeError, AttributeError, ValueError):
        row['error'] = 'invalid'
    except Exception as exc:
        row.update(error='error',exception=type(exc).__name__)
    finally:
        row['model_ns'] = time.perf_counter_ns()-t
    return row['error']


def run_case(arm, spec, policy, b):
    q = spec['q']
    row = dict(arm=arm,id=spec['id'],q=q,ledger=digest(spec['rows'].encode()), model_ns=0)
    policy.note.write_text(spec['rows'])
    def call():
        row['proposal'] = predict(q,b,row)
        return row['proposal']
    t = time.perf_counter_ns()
    row['op'],row['calls'] = route(arm,q,call)
    row['decision'] = execute(policy,row['op'])
    row['ns'] = time.perf_counter_ns()-t
    if arm=='model':
        # Post-timer paired replay. Only synthetic measurements; no extra requests.
        row['ablation'] = ablate(policy,q,row['proposal'])
    return row


def ablate(policy,q,p):
    return {'raw':execute(policy,p),'model-v2':execute(policy,gate2(q,p) if p in OPS else p)}


def schedule(items,arms):
    jobs = [(arm,item) for arm in arms for item in items]
    random.Random(120021).shuffle(jobs)
    return jobs


def measure(folder,b,block,rev):
    data = (ROOT/'inputs12.json').read_bytes()
    hashes = json.loads((ROOT/'hashes12.json').read_text())
    if digest(data)!=hashes['inputs12.json']:
        raise ValueError('input digest')
    items = json.loads(data)
    if any(set(i)!= {'id','q','rows'} for i in items):
        raise ValueError('label leakage')
    arms = LIVE if b is not None else OFFLINE
    with tempfile.TemporaryDirectory() as td, (folder/'raw.jsonl').open('x') as stream:
        policy = setup(Path(td))
        # One warmup per backend, not per arm. Same shared service for both live arms.
        warm = run_case('model' if b is not None else 'direct', WARM,policy,b)
        (folder/'warm.json').write_text(json.dumps(warm))
        if warm['decision'].get('value') != 5 or warm['calls']!=int(b is not None):
            raise ValueError('invalid warmup')
        for arm,spec in schedule(items,arms):
            row = run_case(arm,spec,policy,b)
            row.update(rev=rev,inputs=hashes['inputs12.json'])
            print(json.dumps(row),file=stream,flush=True)
            if row['op'] in ('error','timeout'):
                raise RuntimeError(row['op'])


if __name__=='__main__':
    dest = Path(sys.argv[1]); dest.mkdir(mode=0o700)
    rev = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip() if len(sys.argv)==2 else sys.argv[2]
    measure(dest,None,0,rev)
