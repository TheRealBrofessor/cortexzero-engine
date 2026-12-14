import pytest,json
from bench.diag9 import decode, schedule, score, OPS

def test_contract():
    def row(x):return dict(raw=dict(choices=[dict(message=dict(content=x),finish_reason='stop')]))
    for i,op in enumerate(OPS):
        assert decode(row(json.dumps(dict(op=op))), 'base')==op
        assert decode(row(json.dumps(dict(op='ABC'[i]))),'codes')==op
    for x in ['[]','bad','{"op":"ask","op":"ask"}','{"op":"other"}']:
        assert decode(row(x),'base')=='invalid'
    for e in ['timeout','error']:assert decode(dict(error=e),'base')==e
    with pytest.raises(ValueError):score([])
    jobs=schedule()
    assert len(jobs)==len(set((m,i) for m,i,a in jobs))==162
    with pytest.raises(ValueError):score([{}]*len(jobs))
