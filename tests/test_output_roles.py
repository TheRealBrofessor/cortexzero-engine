import pytest
from czengine.complete13 import decompose


@pytest.mark.parametrize('phrase,expected', [
    ('Find the difference between the two measured amounts at North and South.', 'gap'),
    ('Find the difference between their two recorded values for North and South.', 'gap'),
    ('What is the gap between the readings at North and the readings at South?', 'gap'),
    ('What is the gap between both current readings for North and South?', 'gap'),
    ('What is the gap and the measurements for North and South?', 'gap+values'),
    ('What is the gap between North and South, and the readings?', 'gap+values'),
    ('What are the current figures for North and South?', 'values'),
    ('What are the two site readings: North and South?', 'values'),
    ('Provide the two site measurements for North and South.', 'values'),
    ('Which is smaller and what is the gap and the numbers for North and South?', 'gap+smaller+values'),
    ('What are the figures at North or South?', 'ask'),
    ('What is the gap for North and South and the reading at North?', 'ask'),
    ('What are the values for North and South and the sum?', 'ask'),
    ('Do not show the readings for North and South.', 'ask'),
])
def test_requested_pair_vs_operands(phrase,expected):
    assert decompose(phrase)[0]==expected


@pytest.mark.parametrize('phrase,expected', [
    ('Give me the smaller site and the gap for North and South.', 'gap+smaller'),
    ('Report the gap and the site with the lower reading at North and South.', 'gap+smaller'),
    ('What is the smaller site and the amounts at North and South?', 'smaller+values'),
    ('State the site with the lesser amount and both figures for North and South.', 'smaller+values'),
    ('What is the lower reading at North and South?', 'ask'),
    ('Compare the smaller site between North and South.', 'ask'),
    ('Report the gap between North and South and the lower reading.', 'ask'),
    ('What is the gap and the lower value between North and South?', 'ask'),
    ('Give the smaller site between North and South and its value.', 'ask'),
    ('What is the smaller site between North and South and why?', 'ask'),
])
def test_site_name_vs_single_reading(phrase,expected):
    assert decompose(phrase)[0]==expected
