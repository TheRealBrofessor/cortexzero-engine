import pytest
from czengine.adaptive import dispatch
from czengine.procedures import Memory


@pytest.mark.parametrize('change,expected', [('same',34),('replace',16),('reverse',4),('tie',0),
    ('conflict','defer'),('revoke','defer'),('question','defer'),('missing','defer'),
    ('pair','defer'),('kind','defer'),('identity','defer'),('draft',34)])
def test_dispatch(tmp_path, change, expected):
    from bench.refresh import trial
    assert trial(tmp_path, change, 'current') == expected


def test_no_snapshot():
    with pytest.raises(TypeError):
        dispatch([], {}, 0, 1, 'q', [], evidence={'validated':True,'status':'answered','sources':['x'],'result':34})


def test_score():
    from bench.refresh import correct
    assert correct(0,0) and correct('defer','defer')
    assert not any(correct(v,'defer') for v in [None, 'error', 'timeout', 34])
    assert not correct(False,0)
