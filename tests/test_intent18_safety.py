"""Safety regressions found while replaying R14-R17 under the semantic layer."""
import pytest
from czengine.intent import interpret


def req(q):
    i=interpret(q)
    return sorted(i.requested), i.status


def test_indefinite_pronoun_question_is_a_proposition():
    # "is one the smaller one?" asks a yes/no question about the pair.
    assert interpret('North and South: is one the smaller one?').status=='ambiguous'
    assert interpret('North and South: is one lower?').status=='ambiguous'


def test_explanation_request_is_refused():
    assert interpret('Explain the difference between North and South.').status=='unsupported'
    assert interpret('Explain the discrepancy between North and South.').status=='unsupported'
    assert interpret('Describe the relationship between North and South.').status=='unsupported'


def test_signed_difference_is_refused():
    assert interpret('Give me the signed difference between North and South.').status=='unsupported'


def test_coordinated_output_nouns_are_not_compounds():
    # "difference and values" coordinates two outputs; "gap size" is one compound.
    assert req('Give me the difference and values please between North and South.')==(['gap','values'],'understood')
    assert req('Report the gap and values for North and South.')==(['gap','values'],'understood')


def test_by_how_much_asks_for_the_difference():
    assert req('Which has the lower reading, North or South, and by how much?')==(['gap','smaller'],'understood')
