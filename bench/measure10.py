"""R10 measurement: fresh independent questions, typed result validation.

Gold labels never enter the decision path: items are stripped of 'key' before
routing. Scoring is a separate step that reloads the frozen file.
"""
import json,time,tempfile
from pathlib import Path
from bench.intent8 import intent,execute,decode,PROMPT,SCHEMA
from bench.result10 import gate

EXAMPLES_PROMPT=PROMPT.replace('Request: ','Examples: How far apart are Red and Blue? -> {"op":"gap"}; '
    'Which has less, Red or Blue? -> {"op":"smaller"}; Compare Red and Blue. -> {"op":"ask"}. Request: ')
ARMS=['concept','lfm-base','lfm-examples']
LIVE_ARMS=['lfm-base','lfm-examples']
ROOT=Path(__file__).parent

def load_items(path=None):
    path=ROOT/'r10-inst.json' if path is None else path
    items=json.load(open(path))
    for item in items:item.pop('key',None)
    return items

def proposal_for(arm,q,b):
    if arm=='concept':return dict(op=intent(q,'concept'),calls=0)
    prompt=PROMPT if arm=='lfm-base' else EXAMPLES_PROMPT
    raw=b.generate([dict(role='user',content=prompt+q)],max_tokens=24,seed=42,cache_prompt=False,response_format=SCHEMA)
    choice=raw['choices'][0]
    op=decode(choice['message']['content']) if choice['finish_reason']=='stop' else 'invalid'
    return dict(op=op,calls=1,raw=raw)

def measure(folder,b,block,rev):
    items=load_items()
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as d, (folder/'raw.jsonl').open('x') as out:
        note=Path(d)/'ledger.md'
        from czengine.transfer import Policy
        policy=Policy(Path(d)/'memory.db',note)
        note.write_text('North X1 verified stock units 3\nSouth Y2 verified stock units 8\n')
        policy.approve('gap','Absolute difference between North and South?',5)
        policy.approve('smaller','Which is smaller, North or South?','North')
        arms=LIVE_ARMS if b else ['concept']
        for arm in arms:
            warm=proposal_for(arm,'Absolute difference between North and South?',b)
            (folder/(arm+'-warm.json')).write_text(json.dumps(warm))
            if warm['op']!='gap':raise RuntimeError('warmup failed')
            for item in items:
                spec=item['input']
                note.write_text(spec['rows']);q=spec['q'];start=time.perf_counter_ns()
                p=proposal_for(arm,q,b);proposal=p['op']
                raw_decision=execute(policy,proposal)
                gated=gate(q,proposal)
                gated_decision=execute(policy,gated)
                row=dict(id=spec['id'],arm=arm,proposal=proposal,gated=gated,
                         raw_decision=raw_decision,gated_decision=gated_decision,
                         calls=p['calls'],ns=time.perf_counter_ns()-start,rev=rev,q=q)
                if 'raw' in p:row['raw']=p['raw']
                print(json.dumps(row),file=out,flush=True)
                if proposal not in ('gap','smaller','ask'):raise RuntimeError('invalid proposal')

if __name__=='__main__':
    import subprocess
    dest=Path(__import__('sys').argv[1]);dest.mkdir(parents=True,exist_ok=True)
    measure(dest,None,0,subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
