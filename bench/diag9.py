"""R9: proposal diagnostics only. No operation execution."""
import copy,itertools,json,random,statistics as st,sys,time
from bench.intent8 import cases,OPS,PROMPT,SCHEMA

MODES=['base','codes','free','examples']

def decode(row,mode):
    if 'error' in row:return 'timeout' if row['error']=='timeout' else 'error'
    try:
        c,=row['raw']['choices']
        if c['finish_reason']!='stop':return 'invalid'
        p=json.loads(c['message']['content'],object_pairs_hook=tuple)
        if type(p)!=tuple or len(p)!=1 or p[0][0]!='op':return 'invalid'
        return OPS[(list('ABC') if mode=='codes' else OPS).index(p[0][1])]
    except (TypeError,ValueError,KeyError,IndexError):return 'invalid'

def request(text,enum):
    a=dict(messages=[dict(role='user',content=text)],max_tokens=24,seed=42,cache_prompt=False)
    if enum:
        s=a['response_format']=copy.deepcopy(SCHEMA)
        s['json_schema']['schema']['properties']['op']['enum']=list(enum)
    return a

def schedule():
    jobs=[]
    for j,order in enumerate(itertools.permutations(OPS)):
        for op in OPS:
            jobs.append(('copy',str(j)+op,request('Output exactly this JSON: '+json.dumps(dict(op=op)),order)))
    for case in cases():
        if case['group']!='language':continue
        x=case['input']
        for mode in MODES:
            p=PROMPT
            if mode=='codes':
                for op,k in zip(OPS,'ABC'):p=p.replace(op+' =',k+' =')
            if mode=='examples':
                p=p.replace('Request: ', 'Examples: How far apart are Red and Blue? -> {"op":"gap"}; Which has less, Red or Blue? -> {"op":"smaller"}; Compare Red and Blue. -> {"op":"ask"}. Request: ')
            jobs.append((mode,x['id'],request(p+x['q'],{'codes':'ABC','free':None}.get(mode,OPS))))
    random.Random(9001).shuffle(jobs)
    return jobs

def measure(folder,b,block,rev):
    warm=b.generate(**request(PROMPT+'Absolute difference between North and South?',OPS))
    (folder/'warm.json').write_text(json.dumps(warm))
    if decode(dict(raw=warm),'base')!='gap':raise ValueError('warmup')
    with (folder/'raw.jsonl').open('x') as out:
        for mode,i,args in schedule():
            r=dict(mode=mode,id=i,args=args,revision=rev,backend=b.name)
            start=time.monotonic_ns()
            try:r['raw']=b.generate(**args)
            except TimeoutError:r['error']='timeout'
            except Exception as exc:r.update(error='error',kind=type(exc).__name__)
            r['ms']=(time.monotonic_ns()-start)/1e6
            print(json.dumps(r),file=out,flush=True)
            if 'error' in r:raise RuntimeError(r['error'])

def score(rows):
    jobs=schedule()
    if len(rows)!=len(jobs):raise ValueError('incomplete')
    gold={c['input']['id']:('ask' if c['key']==['ask'] else c['key'][1]) for c in cases() if c['group']=='language'}
    groups={m:{} for m in MODES+['copy']}
    for r,(m,i,a) in zip(rows,jobs):
        if (r.get('mode'),r.get('id'),r.get('args'))!=(m,i,a):raise ValueError('order/input')
        if r['revision']!=rows[0]['revision'] or r['backend']!='lemonade' or ('raw' in r and r['raw']['model']!='CZ-LFM'):raise ValueError('identity')
        groups[m][i]=(i[1:] if m=='copy' else gold[i],decode(r,m),r['ms'])
    result={}
    for m,g in groups.items():
        ms=[x[2] for x in g.values()]
        ok={i for i,(y,p,_) in g.items() if p==y}
        ans={i for i,(y,p,_) in g.items() if p in OPS[:2]}
        base={i for i,(y,p,_) in groups['base'].items() if p==y}
        matrix={o:{z:sum(y==o and p==z for y,p,_ in g.values()) for z in OPS+['invalid','error','timeout']} for o in OPS}
        result[m]=dict(n=len(g),correct=len(ok),matrix=matrix,wrong=sorted(ans-ok),returned=len(ans),median=st.median(ms),sd=st.stdev(ms),answer_ms=st.median(g[i][2] for i in ans) if ans else None)
        if m!='copy':result[m].update(gains=sorted(ok-base),losses=sorted(base-ok))
    return result

if __name__=='__main__':
    with open(sys.argv[1]) as stream:print(json.dumps(score(list(map(json.loads,stream))),indent=2,sort_keys=True))
