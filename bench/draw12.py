"""Freeze matched inputs and SQL-derived keys; never pass the source file to an arm."""
from collections import Counter
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import random
import re
import sqlite3
import sys
from bench.intent8 import TRAIN
from bench.transfer7 import DEMO

ROOT = Path(__file__).resolve().parent


def normalize(q, aliases=None):
    roles = {'north':'aa','south':'bb','red':'aa','blue':'bb'}
    roles.update(aliases or {})
    q = q.replace('{A}','aa').replace('{B}','bb').casefold()
    return ' '.join(roles.get(t,t) for t in re.findall('[a-z0-9]+',q))


def references(before=12):
    sources = DEMO+['How far apart are Red and Blue?','Which has less, Red or Blue?',
                    'Compare Red and Blue.']+[v for a in TRAIN.values() for v in a]
    refs = {normalize(q) for q in sources}
    for n,path in [(5,'cases5'),(7,'r7'),(8,'r8'),(10,'r10-inst'),(11,'r11-inst')]:
        if n>=before:
            continue
        for case in json.loads((ROOT/(path+'.json')).read_text()):
            spec=case.get('input',case)
            aliases={}
            if n==7:
                for row in spec['rows'].splitlines():
                    name,key=row.lower().split()[:2]
                    aliases[name]=aliases[key]='aa' if key.startswith('a') else 'bb'
            refs.add(normalize(spec['q'],aliases))
    return refs


def overlap(items,before=12):
    refs = sorted(references(before))
    matches = []
    for item in items:
        q = normalize(item['q'])
        closest = max(refs,key=lambda r:SequenceMatcher(None,q,r).ratio())
        matches.append(dict(id=item['id'],prompt=q,prior=closest,
                            ratio=round(SequenceMatcher(None,q,closest).ratio(),4),exact=q==closest))
    return sorted(matches,key=lambda x:-x['ratio'])


def draw(items):
    if len(items)!=60 or Counter(x['op'] for x in items)!=dict(gap=20,smaller=20,ask=20):
        raise ValueError('class count')
    rng = random.Random(120022)
    db = sqlite3.connect(':memory:')
    inputs = []; keys = {}; forms = set()
    for i,x in enumerate(items):
        q=x['q']; form=normalize(q)
        if (q.count('{A}')!=1 or q.count('{B}')!=1 or q.index('{A}')>q.index('{B}')
            or not x['why'].strip() or form in forms or set(x)!= {'id','q','op','why'}):
            raise ValueError(x['id'])
        forms.add(form)
        a,b=rng.sample(range(1000),2)
        metric,u=[('stock','units'),('ram','GiB'),('disk','MiB')][i%3]
        rows=f'North X1 verified {metric} {u} {a}\nSouth Y2 verified {metric} {u} {b}\nNorth X1 draft {metric} {u} 1234\n'
        gap,small=db.execute("select max(?,?)-min(?,?),case when ?<? then 'North' else 'South' end",(a,b,a,b,a,b)).fetchone()
        op=x['op']; uid=str(x['id'])
        if uid in keys:
            raise ValueError('duplicate ID')
        keys[uid]=['ask'] if op=='ask' else ['answer',op,['X1','Y2'],u if op=='gap' else 'name',gap if op=='gap' else small]
        inputs.append(dict(id=uid,q=q.format(A='North',B='South'),rows=rows))
    db.close()
    rng.shuffle(inputs)
    return inputs,keys


def build(source,dest):
    raw=source.read_bytes(); items=json.loads(raw)
    inputs,keys=draw(items)
    hashes={'source12.json':hashlib.sha256(raw).hexdigest()}
    for name,obj in [('inputs12.json',inputs),('keys12.json',keys),('nearest12.json',overlap(items))]:
        data=json.dumps(obj,sort_keys=True,indent=1).encode()
        with (dest/name).open('xb') as stream:
            stream.write(data)
        hashes[name]=hashlib.sha256(data).hexdigest()
    with (dest/'hashes12.json').open('x') as stream:
        stream.write(json.dumps(hashes,sort_keys=True,indent=1))


if __name__=='__main__':
    build(ROOT/'source12.json',Path(sys.argv[1]))
