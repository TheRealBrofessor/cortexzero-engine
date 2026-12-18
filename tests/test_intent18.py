"""The typed interpreter must produce obligations, not values."""
import pytest
from czengine.intent import interpret


def obligations(q):
    i=interpret(q)
    return sorted(i.requested), i.status


def test_single_output_obligations():
    assert obligations('What is the gap between North and South?')==(['gap'],'understood')
    assert obligations('Which is smaller, North or South?')==(['smaller'],'understood')
    assert obligations('What are the values for North and South?')==(['values'],'understood')


def test_compound_request_yields_every_obligation():
    got,status=obligations('Give the difference and both readings for North and South.')
    assert status=='understood'
    assert got==['gap','values']
    got,status=obligations('Name the lower site and the difference for North and South.')
    assert status=='understood'
    assert got==['gap','smaller']
    got,status=obligations('List both figures and the gap for North and South.')
    assert got==['gap','values']
    got,status=obligations('Which is smaller and what is the gap and the numbers for North and South?')
    assert got==['gap','smaller','values']


def test_output_choice_is_ambiguous():
    assert interpret('North and South: gap or values?').status=='ambiguous'
    assert interpret('North and South: between the difference and the values, which do you want?').output_choice
    assert interpret('North and South: whichever you prefer is fine.').output_choice


def test_polar_proposition_is_ambiguous():
    assert interpret('North and South: is the gap zero?').status=='ambiguous'
    assert interpret('North and South: are the readings equal?').status=='ambiguous'


def test_negation_and_unsupported_are_refused():
    assert interpret('North and South: do not show the readings.').status=='unsupported'
    assert interpret('North and South: what is the ratio of North to South?').status=='unsupported'
    assert interpret('North and South: which has better quality?').status=='unsupported'


def test_inverted_pair_is_an_entity_choice():
    got,status=obligations('North and South: is it North or South that is lower?')
    assert status=='understood' and got==['smaller']
    got,status=obligations('North and South: is it North or South that has the smaller value?')
    assert status=='understood' and got==['smaller']


def test_trace_is_explainable():
    i=interpret('Estimate the separation between North and South.')
    assert i.trace
    assert any('gap-output' in t for t in i.trace)
