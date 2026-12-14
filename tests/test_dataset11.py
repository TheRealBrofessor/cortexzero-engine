import json,hashlib
from pathlib import Path

def test_frozen_dataset():
    p=Path('bench/r11.json')
    if not p.exists():return
    raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==Path('bench/r11.sha256').read_text().split()[0]
    items=json.loads(raw)
    assert len(items)==48
    from collections import Counter
    assert Counter(x['op'] for x in items)==dict(gap=16,smaller=16,ask=16)
    assert len({x['id'] for x in items})==48
    for x in items:
        assert x['q'].count('{A}')==x['q'].count('{B}')==1
        assert x['q'].index('{A}')<x['q'].index('{B}')
        assert isinstance(x['why'],str) and x['why']
        assert x['op'] in ('gap','smaller','ask')
