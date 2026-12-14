"""Focused transfer diagnostic: build labels outside the dispatch process."""
import ast
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import random
import sys
from bench.draw12 import normalize
from bench.draw13 import refs, fixture

ROOT = Path(__file__).resolve().parent
KINDS = ('alternative','polar','name','numeric')
OPTIONS = {'alternative':{'ask'}, 'polar':{'ask'},
           'name':{'smaller','gap+smaller','smaller+values','gap+smaller+values'},
           'numeric':{'gap','gap+values'}}


def validate(x):
    if not isinstance(x,dict) or set(x) != {'id','kind','q','op','why'}:
        raise ValueError('fields')
    q=x['q']
    if (type(x['id']) is not int or not 1<=x['id']<=32 or
            not all(isinstance(x[k],str) and x[k].strip() for k in ('kind','q','op','why')) or
            x['op'] not in OPTIONS.get(x['kind'],set()) or
            q.count('{A}')!=1 or q.count('{B}')!=1 or q.index('{A}')>=q.index('{B}') or
            q.count('{')!=2 or q.count('}')!=2):
        raise ValueError('invalid item')


def reference_set():
    pool=refs()
    pool.update(normalize(x['q']) for x in json.loads((ROOT/'inputs13.json').read_text()))
    pool.update(normalize(x[1]) for x in json.loads((ROOT/'contrast13.json').read_text()))
    for name in ('test_complete13.py','test_output_roles.py','test_request_guards.py'):
        tree=ast.parse((ROOT.parent/'tests'/name).read_text())
        for node in ast.walk(tree):
            if isinstance(node,ast.Constant) and isinstance(node.value,str):
                norm=normalize(node.value)
                if {'aa','bb'}<=set(norm.split()): pool.add(norm)
    return pool


def build(source,folder):
    raw=source.read_bytes(); items=json.loads(raw)
    if not isinstance(items,list) or len(items)!=32: raise ValueError('size')
    for x in items: validate(x)
    if {x['id'] for x in items}!=set(range(1,33)): raise ValueError('ids')
    seen=set(); rng=random.Random(13141); inputs=[]; labels={}; overlap=[]
    ref=sorted(reference_set())
    for x in sorted(items,key=lambda r:r['id']):
        i=x['id']; kind=x['kind']; op=x['op']; name=f'G{i:02d}'
        if kind!=KINDS[(i-1)//8] or (kind=='numeric' and op!=('gap' if i<=28 else 'gap+values')):
            raise ValueError('stratum '+name)
        q=x['q'].format(A='North',B='South'); n=normalize(q)
        if n in seen or n!=normalize(x['q']): raise ValueError('duplicate or bad mapping '+name)
        seen.add(n)
        ratio,nearest=max((SequenceMatcher(None,n,p).ratio(),p) for p in ref)
        overlap.append(dict(id=name,form=n,prior=nearest,ratio=round(ratio,4),exact=n in ref))
        data,key=fixture(name,q,op,*rng.sample(range(1,1000),2),kind)
        inputs.append(data);labels[name]=key
    checks={'source.json':hashlib.sha256(raw).hexdigest()}
    for file,value in [('questions.json',inputs),('oracle.json',labels),('overlap.json',overlap),('hashes.json',checks)]:
        payload=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
        with (folder/file).open('xb') as stream: stream.write(payload)
        checks[file]=hashlib.sha256(payload).hexdigest()


if __name__=='__main__': build(Path(sys.argv[1]),Path(sys.argv[2]))
