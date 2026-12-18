import pytest
from czengine import model


def test_inferssd_uses_existing_contract(monkeypatch):
    assert hasattr(model, 'LocalBackend')
    b = model.LocalBackend('inferssd', 'CZ-LFM')
    assert b.port == 18081
    monkeypatch.setattr(b, 'request', lambda path: {'data': [{'id': 'CZ-LFM'}]})
    assert b.health()
    with pytest.raises(ValueError):
        model.LocalBackend('unknown', 'x')
    with pytest.raises(ValueError):
        b.generate([], max_tokens=10000)

def test_admission():
    from czengine import adaptive as a
    host=a.Host(25,0,50,0.2,False)
    light=a.Plan(1,'light',2,3,0,4096,0.4)
    lemon=a.Plan(2,'lemonade',14,19,0,4096,1.06)
    ssd=a.Plan(3,'inferssd',14,18,0,4096,1.49)
    options=[ssd,lemon,light]
    assert a.pick(host,options,100,1,verified=True,workflow=True)==0
    assert a.pick(host,options,100,1)==light
    assert a.pick(host,options,100,1,failed=1)==lemon
    assert a.pick(host,options,100,2,failed=2)==ssd
    assert a.pick(host,options,5000,1) is None
    assert a.pick(a.Host(25,0,30,0.5,True),options,100,2) is None
    assert a.pick(a.Host(18,0,30,0.2,False),options,100,2) is None
    assert a.pick(host,[a.Plan(3,'inferssd',14,18,1,4096,1)],100,2) is None