import pytest
from czengine.transfer import Policy
from bench.transfer7 import correct


def test_transfer(tmp_path):
    note=tmp_path/'metrics.md'
    db=tmp_path/'policy.db'
    p=Policy(db,note)
    note.write_text('North X1 verified stock units 17\nSouth Y2 verified stock units 5\n')
    q='Absolute difference between North and South?'
    assert p.ask(q)['status']=='ask'
    with pytest.raises(ValueError): p.approve('gap',q,13)
    p.approve('gap',q,12)
    note.write_text('Gamma A3 verified disk GiB 6\nDelta B4 verified disk GiB 9\n')
    q='What is the gap between Gamma and B4?'
    assert Policy(db,note).ask(q)['value']==3
    assert p.ask('Which is smaller, Gamma or Delta?')['status']=='ask'
    assert p.ask('Do not compute '+q)['status']=='ask'
    assert p.ask('Absolute difference between Gamma and A3?')['status']=='ask'
    p.revoke('gap')
    assert p.ask(q)['status']=='ask'


def test_score():
    assert correct({'status':'ask'},['ask'])
    for bad in [None,{}, {'status':'timeout'}, {'status':'error'}, {'status':'ask','value':34}]:
        assert not correct(bad,['ask'])
    ans=dict(status='answer',method='gap',ids=['A1','B2'],unit='units',value=0)
    gold=['answer','gap',['A1','B2'],'units',0]
    assert correct(ans,gold)
    assert not correct(dict(ans,value=False),gold)
    assert not correct(dict(ans,method='smaller'),gold)
    assert not correct(dict(ans,unit='GiB'),gold)
