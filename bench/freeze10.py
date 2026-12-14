import hashlib,json,sys
from pathlib import Path
items=json.load(open(sys.argv[1]))
assert len(items)==48
from collections import Counter
assert Counter(x['op'] for x in items)==dict(gap=16,smaller=16,ask=16)
assert len({x['id'] for x in items})==48
for x in items:
 assert x['q'].count('{A}')==x['q'].count('{B}')==1 and x['q'].index('{A}')<x['q'].index('{B}')
 assert x['why'] and isinstance(x['why'],str)
seen=set()
for x in items:
 q=x['q'].replace('{A}','North').replace('{B}','South')
 assert q not in seen;seen.add(q)
raw=json.dumps(items,sort_keys=True,indent=1).encode()
Path('bench/r10.json').write_bytes(raw)
Path('bench/r10.sha256').write_text(hashlib.sha256(raw).hexdigest()+'  bench/r10.json\n')
print(len(items),hashlib.sha256(raw).hexdigest())
