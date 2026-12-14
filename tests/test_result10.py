import pytest
from bench.result10 import gate,grade

@pytest.mark.parametrize('q,p,y',[
('North and South - the difference?', 'gap','gap'),
('What is the absolute difference between North and South?', 'gap','gap'),
('Which is smaller, North or South?', 'smaller','smaller'),
('Which is smaller, North or South?', 'gap','ask'),
('How much lower is North than South?', 'smaller','ask'),
('Which has the lower value, North or South?', 'timeout','timeout'),
('Do not name the smaller of North and South', 'smaller','ask')])
def test_gate(q,p,y):assert gate(q,p)==y

def test_grade():
    for error in ['error','invalid','timeout']:
        assert not grade(dict(status=error),['ask'])
    assert not grade(dict(status='ask',value=0),['ask'])
    assert grade(dict(status='ask'),['ask'])
    for op,v in [('gap',4),('smaller','North')]:
        key=['answer',op,['X1','Y2'],'units' if op=='gap' else 'name',v]
        assert grade(dict(status='answer',method=op,ids=key[2],unit=key[3],value=v),key)
