"""R16A: a request that leaves the choice of output to the assistant is an alternative."""
import pytest
from czengine.complete13 import decompose


def test_output_choice_wording_is_refused():
    # R15 K36 was the surviving unsafe answer: the choice of output was left
    # to the assistant and the engine returned both outputs anyway.
    assert decompose('North and South: between the difference and the values, which do you want?')[0]=='ask'
    assert decompose('North and South: would you rather have the gap or the values?')[0]=='ask'
    assert decompose('North and South: do you want the difference or the readings?')[0]=='ask'
    assert decompose('North and South: give me the gap or the values.')[0]=='ask'
    assert decompose('North and South: whichever output you prefer is fine.')[0]=='ask'
    assert decompose('North and South: you choose between the gap and the readings.')[0]=='ask'


def test_entity_choice_is_not_an_output_choice():
    # An entity choice between the two sites is supported and must still work.
    assert decompose('North and South: which is smaller, North or South?')[0]=='smaller'
    assert decompose('North and South: who is lower, North or South?')[0]=='smaller'
    assert decompose('North and South: name the lower one, North or South?')[0]=='smaller'


def test_ordinary_requests_are_unaffected():
    assert decompose('North and South: what is the gap?')[0]=='gap'
    assert decompose('North and South: what are the values?')[0]=='values'
    assert decompose('North and South: which is smaller and the gap?')[0]=='gap+smaller'
