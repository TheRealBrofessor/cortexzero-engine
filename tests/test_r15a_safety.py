"""R15A: a coordinated plural output noun must not produce a partial answer."""
import pytest
from czengine.complete13 import decompose


def test_coordinated_plural_is_a_values_request():
    # R14 H26 was the only unsafe answer: the gap came back without the readings.
    assert decompose('North and South: difference and values please.')[0]=='gap+values'
    assert decompose('North and South: gap and readings.')[0]=='gap+values'
    assert decompose('North and South: the difference plus the figures.')[0]=='gap+values'


def test_coordinated_plural_with_lower_is_compound():
    assert decompose('North and South: which is smaller and the values?')[0]=='smaller+values'


def test_verbless_plural_with_a_named_request_is_compound():
    assert decompose('North and South: which is smaller and both readings.')[0]=='smaller+values'


def test_no_partial_answers():
    for q in ('North and South: difference and values please.',
              'North and South: the gap and the readings.'):
        plan,route=decompose(q)
        assert 'values' in plan.split('+'),q
