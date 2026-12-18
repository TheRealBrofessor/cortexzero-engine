"""The contract validator must catch omissions, extras and wrong types."""
import pytest
from czengine.contract import validate
from czengine.intent import interpret


def answer(status='answer',outputs=None,ids=('X1','Y2')):
    out=dict(status=status)
    if outputs is not None: out['outputs']=outputs
    if ids is not None: out['ids']=list(ids)
    return out


def test_complete_answer_satisfies():
    i=interpret('Give the difference and both readings for North and South.')
    v=validate(i,answer(outputs={'gap':[5,'units'],'values':[[3,8],'units']}))
    assert v.ok and v.status=='satisfied'


def test_missing_output_is_incomplete_not_ok():
    i=interpret('Give the difference and both readings for North and South.')
    v=validate(i,answer(outputs={'gap':[5,'units']}))
    assert not v.ok and v.status=='incomplete' and v.missing==('values',)


def test_unrequested_output_is_extra():
    i=interpret('What is the gap between North and South?')
    v=validate(i,answer(outputs={'gap':[5,'units'],'values':[[3,8],'units']}))
    assert not v.ok and v.status=='extra' and v.unexpected==('values',)


def test_wrong_type_is_wrong():
    i=interpret('What is the gap between North and South?')
    v=validate(i,answer(outputs={'gap':['five','units']}))
    assert not v.ok and v.status=='wrong'


def test_ambiguous_intent_is_uncertain():
    i=interpret('North and South: gap or values?')
    v=validate(i,answer(outputs={'gap':[5,'units']}))
    assert not v.ok and v.status=='uncertain'


def test_interpreter_disagreement_with_requested_set_is_detected():
    i=interpret('What is the gap between North and South?')
    v=validate(i,answer(outputs={'gap':[5,'units']}),requested={'gap','values'})
    assert not v.ok and v.status=='uncertain' and v.missing==('values',)


def test_wrong_records_are_rejected():
    i=interpret('What is the gap between North and South?')
    v=validate(i,answer(outputs={'gap':[5,'units']},ids=('X1','X9')))
    assert not v.ok and v.status=='wrong'
