import pytest
from bench.score10 import score,load_labels,classify

def test_classify():
    assert classify(['ask'])=='ask'
    assert classify(['answer','gap',['X1','Y2'],'units',3])=='gap'

def test_score(tmp_path):
    gold={'Q0':dict(input=dict(id='Q0'),key=['ask'])}
    rows=[dict(id='Q0',arm='concept',proposal='ask',gated='ask',raw_decision=dict(status='ask'),gated_decision=dict(status='ask'),ns=1)]
    r=score(rows,gold)['concept-raw']
    assert r['correct']==1 and r['asks']==1 and r['wrong']==[]
    with pytest.raises(ValueError):score([],gold)
