"""Class-membership fixes found on the R18 development draw."""
import pytest
from czengine.intent import interpret


def req(q):
    i=interpret(q)
    return sorted(i.requested), i.status


def test_imperative_verb_at_the_front_is_a_request_not_an_output():
    # "Measure the gap" and "Count the difference" name a verb that also
    # exists as a measurement noun. In imperative position it is a request.
    assert req('Measure the gap between North and South.')==(['gap'],'understood')
    assert req('Count the difference between North and South.')==(['gap'],'understood')


def test_share_is_a_request_verb_not_unsupported_arithmetic():
    assert req('Share the two readings for North and South.')==(['values'],'understood')


def test_singular_measurement_noun_is_not_a_pair_request():
    # "the lower reading" names one measurement; "the two readings" names the pair.
    assert req('Which name goes with the lower reading, North or South?')==(['smaller'],'understood')
    assert req('What is the reading at North?')!= (['values'],'understood')


def test_compound_noun_does_not_add_an_obligation():
    # "gap size" is one thing: the magnitude of the gap.
    assert req('What gap size separates North and South?')==(['gap'],'understood')


def test_plural_pair_request_is_understood():
    assert req('Read off both values for North and South, plus their gap.')==(['gap','values'],'understood')
    assert req('Share the two readings for North and South.')==(['values'],'understood')
