import pytest
from bench.score11 import score,load_labels,classify,VARIANTS

def test_classify():
    assert classify(['ask'])=='ask'
    assert classify(['answer','gap',['X1','Y2'],'units',3])=='gap'

def test_variants():
    assert VARIANTS==('raw','v1','v2')

def test_score():
    gold={'Q0':dict(input=dict(id='Q0'),key=['ask'])}
    rows=[dict(id='Q0',arm='concept',proposal='ask',gated_v1='ask',gated_v2='ask',
               raw_decision=dict(status='ask'),v1_decision=dict(status='ask'),v2_decision=dict(status='ask'),ns=1)]
    r=score(rows,gold)['concept-v2']
    assert r['correct']==1 and r['asks']==1 and r['wrong']==[]
    with pytest.raises(ValueError):score([],gold)
