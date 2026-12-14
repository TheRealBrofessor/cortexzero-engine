import pytest
from bench.draw13 import fixture


def test_offline_contract_and_isolation():
    from bench.guard_trial import execute, score
    x,k=fixture('G01','Which is smaller, North or South?', 'smaller',8,3,'name')
    y,l=fixture('G02','Is the gap between North and South big?', 'ask',3,7,'polar')
    data=[x,y]; keys={'G01':k,'G02':l};rows=execute(data)
    assert rows==execute(data) and all(not r['calls'] for r in rows)
    assert score(rows,data,keys)['correct']==2
    for bad in [[rows[0],rows[0]],rows[:-1],[dict(rows[0],calls=1),rows[1]],
                [dict(rows[0],ledger='bad'),rows[1]],[dict(rows[0],q=y['q']),rows[1]]]:
        with pytest.raises(ValueError): score(bad,data,keys)
    with pytest.raises(ValueError): execute([dict(x,op='smaller')])
    for bad,expected in [({'status':'timeout'},'failure'),({'status':'ask','outputs':{}},'wrong'),
                         ({'status':'ask'},'miss'),(dict(rows[0]['decision'],outputs={}), 'partial')]:
        assert score([dict(rows[0],decision=bad),rows[1]],data,keys)['ids'][expected]==['G01']
