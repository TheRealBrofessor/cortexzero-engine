import pytest
from bench.instantiate10 import build

def test_build():
    items=[dict(op=['gap','smaller','ask'][i%3],q='{A} and {B}? x'+str(i),why='w') for i in range(48)]
    out=build(items)
    assert len(out)==48 and len({r['input']['id'] for r in out})==48
    assert build(items)==out
    with pytest.raises(AssertionError):build(items[:47])
