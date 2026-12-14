import json,pytest
from bench.freeze10 import build

def test_build():
    items=[dict(id=str(i),q='{A} and {B}? x'+str(i),op=['gap','smaller','ask'][i%3],why='w'+str(i)) for i in range(48)]
    assert len(build(items))>0
    with pytest.raises(AssertionError):build(items[:47])
    bad=[dict(x) for x in items];bad[0]['q']='{A} only'
    with pytest.raises(AssertionError):build(bad)
