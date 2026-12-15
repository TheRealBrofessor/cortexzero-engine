"""R13 control prompts must keep their meaning under the compositional interpreter."""
import pytest
from czengine.intent import interpret


def req(q):
    i=interpret(q)
    return sorted(i.requested), i.status


def test_weak_comparison_stems_are_understood():
    assert req('Compute the differential between North and South.')==(['gap'],'understood')
    assert req('For North and South give me the differential and both readings.')==(['gap','values'],'understood')
    assert req('How great is the interval between North and South?')==(['gap'],'understood')
    assert req('Which trails, North or South?')==(['smaller'],'understood')
    assert req('Which is behind, North or South?')==(['smaller'],'understood')
    assert req('Which of North and South trails and what is the gap?')==(['gap','smaller'],'understood')
    assert req('Which of North and South is behind? Give both readings and the gap.')==(['gap','smaller','values'],'understood')
    assert req('For North and South, identify who trails and list both values.')==(['smaller','values'],'understood')


def test_reason_request_and_unknown_attribute_are_refused():
    assert interpret('Who trails between North and South and why?').status=='unsupported'
    assert interpret('Who trails between North and South in annual sales?').status=='unsupported'
    assert interpret('Do not report the differential for North and South.').status=='unsupported'
    assert interpret('Which of North and South lags and what is the total?').status=='unsupported'


def test_operand_binding_versus_pair_scope():
    # Readings bound to each site are operands; readings scoped to the pair are output.
    assert req('What is the gap between the readings at North and South?')==(['gap'],'understood')
    assert req('What are the readings for North and South?')==(['values'],'understood')


def test_pair_quantifier_must_modify_the_measurement_noun():
    # "both the gap size and the smaller site" distributes over two outputs.
    assert req('Give me both the gap size and the smaller site between North and South.')==(['gap','smaller'],'understood')
