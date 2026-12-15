"""R17A: ordinary request vocabulary must not change the meaning of a request."""
import pytest
from czengine.complete13 import decompose


def test_request_verbs_and_modifiers_are_accepted():
    assert decompose('North and South: I need to know which is lower between North and South and the gap.')[0]=='gap+smaller'
    assert decompose('North and South: which one is minimal, North or South?')[0]=='smaller'
    assert decompose('North and South: which one is the least?')[0]=='smaller'


def test_coordinated_plurals_with_modifiers_are_complete_answers():
    # These two R16 prompts became partial answers when the vocabulary grew but
    # the coordination rule still required a bare plural. A partial answer is unsafe.
    assert decompose('North and South: what is the difference between North and South, and which values correspond to each?')[0]=='gap+values'
    assert decompose('North and South: I need the gap between North and South and their complete readings.')[0]=='gap+values'
    assert decompose('North and South: difference and values please.')[0]=='gap+values'


def test_site_bound_plural_is_still_an_operand():
    assert decompose('What is the gap between the readings at North and the readings at South?')[0]=='gap'
    assert decompose('North and South: gap and the values for North.')[0]=='ask'
