"""Synthetic-only operation proposals. Never add approvals from model output."""
from collections import Counter
from pathlib import Path
import hashlib,json,math,re,statistics,sys,tempfile,time
from czengine.transfer import Policy,parse
from bench.transfer7 import correct

ROOT=Path(__file__).parent
OPS=['gap','smaller','ask']
SCHEMA={'type':'json_schema','json_schema':{'name':'route','strict':True,'schema':{
    'type':'object','properties':{'op':{'type':'string','enum':OPS}},'required':['op'],'additionalProperties':False}}}
PROMPT=('Choose the requested operation, never calculate. gap = magnitude of the difference, '
        'smaller = identify the entity with the lower value, ask = unclear, negated, other or multiple requests. '
        'Return only JSON with key op. Request: ')
CONCEPTS={'gap':set('gap difference differ apart distance separation disparity discrepancy spread margin shortfall delta equalize separates separate magnitude offset balance'.split()),
          'smaller':set('lower smaller fewer least lesser less minimum lowest smallest fewest behind trails trailing shorter lighter'.split())}
BLOCK=set('no not never neither without avoid ignore except sum total combined add average ratio percentage percent higher bigger greater larger most more maximum highest largest both instead product subtract signed either double'.split())
TRAIN={
'gap':['absolute difference between','what is the gap between','how far apart are','by how much do the values differ','what is the magnitude of the difference','how many to equalize','what is the separation','give me the distance between'],
'smaller':['which is smaller or','which has less or','which has the lower value or','name the lower of','who has fewer','identify the minimum','which is least','what is the name of the smaller one'],
'ask':['compare','what is the total','do not calculate the gap','which is larger','give the average','tell me about','which is higher','add both']}


def words(text): return re.findall('[a-z]+',text.lower())
COUNTS={k:Counter(t for phrase in v for t in words(phrase)) for k,v in TRAIN.items()}
VOC=set().union(*COUNTS.values())


def intent(q,mode):
    if mode=='grammar':
        try:return parse(q)[0]
        except ValueError:return 'ask'
    tokens=words(q.replace('North','').replace('South',''))
    if mode=='bayes':
        ranks=sorted((sum(math.log((c[w]+1)/(c.total()+len(VOC))) for w in tokens if w in VOC),k) for k,c in COUNTS.items())
        return ranks[-1][1] if ranks[-1][0]-ranks[-2][0]>=0.5 else 'ask'
    if mode!='concept':raise ValueError(mode)
    bag=set(tokens)
    if bag&BLOCK or re.search(r"n['’]t\b",q.lower()):return 'ask'
    scores={k:len(bag&v)/math.sqrt(len(v)*max(1,len(bag))) for k,v in CONCEPTS.items()}
    hits=[k for k,v in scores.items() if v>0]
    return hits[0] if len(hits)==1 else 'ask'


def decode(text):
    obj=json.loads(text,object_pairs_hook=tuple)
    if not isinstance(obj,tuple) or len(obj)!=1 or obj[0][0]!='op' or obj[0][1] not in OPS:raise ValueError('invalid')
    return obj[0][1]


def infer(b,q):
    row={'calls':1,'op':'error'}
    try:
        raw=b.generate([dict(role='user',content=PROMPT+q)],max_tokens=24,seed=42,cache_prompt=False,response_format=SCHEMA)
        row['raw']=raw
        choice=raw['choices'][0]
        row['op']=decode(choice['message']['content']) if choice['finish_reason']=='stop' else 'invalid'
    except TimeoutError: row['op']='timeout'
    except (KeyError,IndexError,TypeError,ValueError):row['op']='invalid'
    except Exception as exc:row['error']=type(exc).__name__
    return row


def cases():
    data=(ROOT/'r8.json').read_bytes()
    if hashlib.sha256(data).hexdigest()!=(ROOT/'r8.sha256').read_text().split()[0]:raise ValueError('digest')
    return json.loads(data)


def execute(policy,op):
    if op=='ask':return {'status':'ask'}
    if op not in OPS:return {'status':op}
    return policy.ask('Absolute difference between North and South?' if op=='gap' else 'Which is smaller, North or South?')


def measure(folder,b,block,rev):
    items=[c['input'] for c in cases()]
    with tempfile.TemporaryDirectory() as d, (folder/'raw.jsonl').open('x') as output:
        path=Path(d)/'ledger.md';policy=Policy(Path(d)/'memory.db',path)
        path.write_text('North X1 verified stock units 3\nSouth Y2 verified stock units 8\n')
        policy.approve('gap','Absolute difference between North and South?',5)
        policy.approve('smaller','Which is smaller, North or South?','North')
        for mode in ([b.name] if b else ['grammar','concept','bayes']):
            path.write_text('North X1 verified stock units 3\nSouth Y2 verified stock units 8\n')
            q='Absolute difference between North and South?'
            warm=infer(b,q) if b else dict(op=intent(q,mode))
            (folder/(mode+'-warm.json')).write_text(json.dumps(warm))
            if warm['op']!='gap' or execute(policy,warm['op'])['value']!=5:raise RuntimeError('warmup failed')
            for item in items:
                path.write_text(item['rows']);q=item['q'];start=time.perf_counter_ns()
                r=infer(b,q) if b else dict(op=intent(q,mode),calls=0)
                r['decision']=execute(policy,r['op']);r['ns']=time.perf_counter_ns()-start
                r.update(input=item,mode=mode,rev=rev)
                print(json.dumps(r),file=output,flush=True)
                if r['op'] in ('timeout','error'):raise RuntimeError(r['op'])


def score(rows):
    labels={c['input']['id']:c for c in cases()}
    assert len(labels)==len(cases())
    idx={(r['mode'],r['input']['id']):r for r in rows}
    assert len(idx)==len(rows)
    report={}
    for mode in sorted({m for m,_ in idx}):
        assert {i for m,i in idx if m==mode}==set(labels)
        for i,c in labels.items():
            r=idx[mode,i];assert r['input']==c['input']
            if r['calls']==0:assert r['op']==intent(r['input']['q'],mode)
            elif r['op'] in OPS:assert decode(r['raw']['choices'][0]['message']['content'])==r['op']
        for group in ('language','guard'):
            subset=[idx[mode,i] for i,c in labels.items() if c['group']==group]
            ok=[r for r in subset if correct(r['decision'],labels[r['input']['id']]['key'])]
            ans=[r for r in subset if r['decision']['status']=='answer']
            times=[r['ns']/1e6 for r in subset]
            report[mode+'-'+group]=dict(n=len(subset),correct=len(ok),answers=len(ans),good=sum(r in ok for r in ans),
                wrong=[r['input']['id'] for r in ans if r not in ok],calls=sum(r['calls'] for r in subset),
                asks=sum(r['decision']['status']=='ask' for r in subset),good_asks=sum(r['decision']['status']=='ask' for r in ok),
                errors=sum(r['op'] not in OPS for r in subset),median_ms=statistics.median(times),sd_ms=statistics.stdev(times))
    return report


if __name__=='__main__':
    if sys.argv[1]=='score':print(json.dumps(score([json.loads(s) for f in sys.argv[2:] for s in Path(f).read_text().splitlines()]),indent=2))
    else:
        import subprocess
        dest=Path(sys.argv[1]);dest.mkdir();measure(dest,None,0,subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
