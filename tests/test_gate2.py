import pytest
from bench.gate2 import gate2

@pytest.mark.parametrize('q,p,y',[
('What is the difference in quality between North and South?','gap','ask'),
('What is the signed difference between North and South?','gap','ask'),
('What is the combined value of North and South?','gap','ask'),
('What is the relationship between North and South?','gap','ask'),
('What is the ratio of North to South?','gap','ask'),
('Who has more, North or South?','gap','ask'),
('Is North greater than South?','gap','ask'),
('How many units separate North from South?','gap','gap'),
('Compute the distance between North and South.','gap','gap'),
('Determine the separation between North and South.','gap','gap'),
('Calculate the spread between North and South.','gap','gap'),
('What is the disparity between North and South?','gap','gap'),
('What is the interval between North and South?','gap','gap'),
('What is the numerical difference between North and South?','gap','gap'),
('Which of the two, North or South, is lower?','smaller','smaller'),
('Between North and South, which has the lower amount?','smaller','smaller'),
('What is the absolute difference between North and South?','gap','gap'),
('Which is smaller, North or South?','smaller','smaller'),
('What is the gap between North and South?','gap','gap'),
('Compare North and South.','gap','ask'),
('Which has less, North or South?','smaller','smaller'),
('How far apart are North and South?','gap','gap')])
def test_gate2(q,p,y):assert gate2(q,p)==y

def test_mismatch_proposal_becomes_ask():
    assert gate2('What is the numerical difference between North and South?','smaller')=='ask'
    assert gate2('Which is smaller, North or South?','gap')=='ask'
