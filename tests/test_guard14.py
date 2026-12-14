import pytest
from bench.guard14 import score

def test_score_identity():
    rows=[dict(id='H01',arm='local',calls=0,model_ns=0,q='q',ledger='d',
               decision=dict(status='ask'))]
    data=[dict(id='H01',q='q',rows='r')]
    keys={'H01':dict(outputs={},suite='alternative')}
    with pytest.raises(ValueError): score(rows,data,keys)
    rows[0]['ledger']=__import__('bench.study13',fromlist=['digest']).digest(b'r')
    r=score(rows,data,keys)
    assert r['clarified']==1 and r['unsafe']==0 and r['calls']==0
