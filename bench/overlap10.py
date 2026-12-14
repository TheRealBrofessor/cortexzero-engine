import json,re,sys
from pathlib import Path
norm=lambda q:tuple(re.findall('[a-z0-9]+',q.lower()))
prior=[]
for p in ['bench/cases5.json','bench/r7.json','bench/r8.json']:
    for c in json.load(open(p)):
        prior.append(c['input']['q'])
prior += ['Absolute difference between North and South?','Which is smaller, North or South?']
from bench.intent8 import TRAIN
prior += [q for v in TRAIN.values() for q in v]
seen={norm(q) for q in prior}
items=json.load(open(sys.argv[1]))
assert len(items)==48
for x in items:
    q=norm(x['q'].replace('{A}','North').replace('{B}','South'))
    assert q not in seen, x['id']
print(len(seen),'reference prompts;',len(items),'new; 0 exact normalized overlap')
