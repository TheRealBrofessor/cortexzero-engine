"""R17B: an inverted entity choice matches the pair and the comparison phrase."""
import pytest
from czengine.complete13 import decompose


def test_inverted_entity_choice_with_comparison_phrase():
    assert decompose('North and South: is it North or South that is lower?')[0]=='smaller'
    assert decompose('North and South: is it North or South that has the smaller value?')[0]=='smaller'
    assert decompose('North and South: is it North or South that is the smaller one?')[0]=='smaller'
    assert decompose('North and South: is it North or South that has the least?')[0]=='smaller'


def test_yes_no_propositions_stay_out_of_scope():
    assert decompose('North and South: is the gap zero?')[0]=='ask'
    assert decompose('North and South: is North larger than South?')[0]=='ask'
    assert decompose('North and South: are the readings equal?')[0]=='ask'
    assert decompose('North and South: is North lower than South?')[0]=='ask'


def test_a_quantity_request_is_not_an_entity_choice():
    # "the lower value" alone is a quantity request and must stay out of scope.
    assert decompose('North and South: what is the lower value?')[0]=='ask'
