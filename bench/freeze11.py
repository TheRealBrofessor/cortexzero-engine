"""Freeze the R11 fresh validation set: structure, class balance, no overlap."""
import hashlib,json,re,sys
from collections import Counter
from pathlib import Path

def build(items):
    assert len(items)==48
    assert Counter(x['op'] for x in items)==dict(gap=16,smaller=16,ask=16)
    assert len({x['id'] for x in items})==48
    for x in items:
        assert x['q'].count('{A}')==x['q'].count('{B}')==1 and x['q'].index('{A}')<x['q'].index('{B}')
        assert isinstance(x['why'],str) and x['why']
        assert x['op'] in ('gap','smaller','ask')
    seen=set()
    for x in items:
        q=x['q'].replace('{A}','North').replace('{B}','South')
        assert q not in seen;seen.add(q)
    raw=json.dumps(items,sort_keys=True,indent=1).encode()
    return raw

if __name__=='__main__':
    raw=build(json.load(open(sys.argv[1])))
    Path('bench/r11.json').write_bytes(raw)
    Path('bench/r11.sha256').write_text(hashlib.sha256(raw).hexdigest()+'  bench/r11.json\n')
    print(len(json.loads(raw)),hashlib.sha256(raw).hexdigest())
