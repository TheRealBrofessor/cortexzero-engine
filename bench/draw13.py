"""Independent language IDs, SQL-derived outputs, predeclared controls and overlap."""
from collections import Counter
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import random
import sqlite3
import sys
from bench.draw12 import normalize, references

ROOT=Path(__file__).resolve().parent
QUOTAS={'gap':6,'smaller':6,'values':6,'gap+smaller':6,'gap+values':6,'smaller+values':6,
        'gap+smaller+values':6,'ask':18}
# Deliberately exercise escalation, independent of the fresh draw. Not blind.
CONTROLS=[
    ('Compute the differential between North and South.','gap'),
    ('How great is the interval between North and South?','gap'),
    ('Which trails, North or South?','smaller'),
    ('Which is behind, North or South?','smaller'),
    ('For North and South give me the differential and both readings.','gap+values'),
    ('For North and South, identify who trails and list both values.','smaller+values'),
    ('Which of North and South trails and what is the gap?','gap+smaller'),
    ('Which of North and South is behind? Give both readings and the gap.','gap+smaller+values'),
    ('Do not report the differential for North and South.','ask'),
    ('Who trails between North and South in annual sales?','ask'),
    ('Who trails between North and South and why?','ask'),
    ('Which of North and South lags and what is the total?','ask')]


def refs():
    base=references()
    base.update(normalize(i['q']) for i in json.loads((ROOT/'inputs12.json').read_text()))
    base.update(normalize(x[1]) for x in json.loads((ROOT/'stress12.json').read_text()))
    base.update(normalize(q) for q,_ in CONTROLS)
    base.add(normalize('List both figures and the gap for Red and Blue.'))
    return base


def fixture(i,q,kind,a,b,suite):
    rows=f'North X1 verified stock units {a}\nSouth Y2 verified stock units {b}\nNorth X1 draft stock units 9999\n'
    con=sqlite3.connect(':memory:')
    gap,name=con.execute("select abs(?-?),case when ?<? then 'North' else 'South' end",(a,b,a,b)).fetchone()
    con.close()
    result={'gap':[gap,'units'],'smaller':[name,'name'],'values':[[a,b],'units']}
    outputs={k:result[k] for k in kind.split('+')} if kind!='ask' else {}
    return dict(id=i,q=q,rows=rows),dict(kind=kind,outputs=outputs,suite=suite)


def build(src,dest):
    raw=src.read_bytes(); items=json.loads(raw)
    if Counter(x['op'] for x in items)!=QUOTAS or {x['id'] for x in items}!=set(range(1,61)):
        raise ValueError('bad quotas')
    rng=random.Random(13006); forms=set(); inputs=[]; labels={}; near=[]; prior=sorted(refs())
    def add(i,q,op,suite):
        a,b=rng.sample(range(1,1000),2)
        x,labels[i]=fixture(i,q,op,a,b,suite)
        inputs.append(x)
    for item in items:
        q=item['q']; form=normalize(q); i='L%02d'%item['id']
        if (set(item)!={'id','q','op','why'} or not item['why'].strip() or form in forms or
            q.count('{A}')!=1 or q.count('{B}')!=1 or q.index('{A}')>=q.index('{B}')):
            raise ValueError('bad item '+i)
        forms.add(form)
        nearest=max(prior,key=lambda p:SequenceMatcher(None,p,form).ratio())
        near.append(dict(id=i,prompt=form,prior=nearest,exact=form==nearest,
                         ratio=round(SequenceMatcher(None,nearest,form).ratio(),4)))
        add(i,q.format(A='North',B='South'),item['op'],'language')
    for n,(q,op) in enumerate(CONTROLS,1):add('C%02d'%n,q,op,'controls')
    rng.shuffle(inputs)
    hashes={'source13.json':hashlib.sha256(raw).hexdigest()}
    for name,obj in [('inputs13.json',inputs),('keys13.json',labels),('nearest13.json',sorted(near,key=lambda x:-x['ratio']))]:
        data=json.dumps(obj,sort_keys=True,indent=1).encode()
        with (dest/name).open('xb') as stream:stream.write(data)
        hashes[name]=hashlib.sha256(data).hexdigest()
    with (dest/'hashes13.json').open('x') as stream:json.dump(hashes,stream,sort_keys=True,indent=1)


if __name__=='__main__':build(ROOT/'source13.json',Path(sys.argv[1]))
