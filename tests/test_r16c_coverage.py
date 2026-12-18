"""R16C: a comparison phrase is allowed when an unsigned difference is also requested."""
import pytest
from czengine.complete13 import decompose


def test_comparison_with_difference_request_is_answered():
    assert decompose("North and South: whose North is lower than South, and what's the difference?")[0]=='gap+smaller'
    assert decompose("North and South: which is lower than the other, and what is the difference?")[0]=='gap+smaller'


def test_signed_comparisons_stay_out_of_scope():
    assert decompose('North and South: how much lower is North than South?')[0]=='ask'
    assert decompose('North and South: what is North minus South?')[0]=='ask'
    assert decompose('North and South: is North lower than South?')[0]=='ask'
    assert decompose('North and South: which has less than the other?')[0]=='ask'
