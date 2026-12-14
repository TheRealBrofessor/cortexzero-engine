import pytest
from bench.run10 import variants,score

def test_variants():
    q='Which is smaller, North or South?'
    assert variants(q,'smaller')=={'concept':'smaller','result_gate':'smaller','strict':'smaller'}
    assert variants('North and South - the outcome?','gap')['strict']=='ask'
    assert variants('What is the absolute difference between North and South?','gap')['strict']=='gap'

def test_score():
    items=[dict(group='language',key=['ask'],input=dict(id='Q0',q='q',rows=''))]
    rows=[dict(id='Q0',mode='concept',q='q',proposal='ask',accepted='ask',decision=dict(status='ask'),ns=1)]
    assert score(rows,items)['concept-language']['correct']==1
    with pytest.raises(ValueError):score([],items)
