"""R16B: an inverted entity choice is a request for the lower site name."""
import pytest
from czengine.complete13 import decompose


def test_inverted_entity_choice_is_answered():
    assert decompose('North and South: is it North or South that is lower?')[0]=='smaller'
    assert decompose('North and South: is North or South smaller?')[0]=='smaller'
    assert decompose('North and South: are North or South the lower one?')[0]=='smaller'


def test_yes_no_propositions_stay_out_of_scope():
    assert decompose('North and South: is the gap zero?')[0]=='ask'
    assert decompose('North and South: is North larger than South?')[0]=='ask'
    assert decompose('North and South: are the readings equal?')[0]=='ask'
    assert decompose('North and South: is North lower than South?')[0]=='ask'
