"""R15C: ordinary vocabulary, repeated site mentions and bare plural requests."""
import pytest
from czengine.complete13 import decompose


def test_ordinary_vocabulary_is_accepted():
    assert decompose('North and South: how far apart are they?')[0]=='gap'
    assert decompose('North and South: which record has the lower reading?')[0]=='smaller'
    assert decompose('North and South: whose reading is lower?')[0]=='smaller'
    assert decompose('North and South: whose reading is lower and the difference?')[0]=='gap+smaller'
    assert decompose('North and South: whose is lower and the gap between them?')[0]=='gap+smaller'


def test_repeated_site_mention_is_accepted():
    assert decompose('North and South: who is lower, North or South?')[0]=='smaller'
    assert decompose('North and South: North and South readings.')[0]=='values'


def test_reversed_operand_order_stays_out_of_scope():
    assert decompose('Give the gap between South and North.')[0]=='ask'


def test_single_site_extra_output_stays_out_of_scope():
    assert decompose('What is the gap for North and South and the reading at North?')[0]=='ask'


def test_site_bound_plural_is_not_a_bare_request():
    assert decompose('North and South: the difference between the readings at North and the readings at South?')[0]=='gap'
