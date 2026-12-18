"""Coverage regressions found while replaying R14-R17 under the semantic layer."""
import pytest
from czengine.intent import interpret


def req(q):
    i=interpret(q)
    return sorted(i.requested), i.status


def test_selection_noun_makes_an_entity_choice_not_a_proposition():
    assert req('Which is the smaller one, North or South?')==(['smaller'],'understood')
    assert req('Which one is lower, North or South?')==(['smaller'],'understood')
    assert req('Which one is minimal, North or South?')==(['smaller'],'understood')


def test_elliptical_noun_phrase_request_is_understood():
    assert req('North and South: the gap plus the readings.')==(['gap','values'],'understood')
    assert req('North and South: difference and values please.')==(['gap','values'],'understood')
    assert req('North and South: gap and values.')==(['gap','values'],'understood')


def test_entity_choice_with_a_second_output_is_not_an_output_choice():
    assert req('Whose reading is lower, North or South, and what is the difference?')==(['gap','smaller'],'understood')
    assert req('Which is lower, North or South, and what is the gap?')==(['gap','smaller'],'understood')


def test_explicit_output_restriction_is_an_unsupported_constraint():
    assert interpret('Among North and South, which has the smaller value - name only.').status=='unsupported'
