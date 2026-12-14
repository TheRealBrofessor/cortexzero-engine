"""R15B: a lower-site request may name the site with a plain noun phrase."""
import pytest
from czengine.complete13 import decompose


def test_lower_one_is_a_name_request():
    assert decompose('North and South: the smaller one and the gap.')[0]=='gap+smaller'
    assert decompose('North and South: the lower one and the difference?')[0]=='gap+smaller'
    assert decompose('North and South: give me the lower one.')[0]=='smaller'
    assert decompose('North and South: the smallest one.')[0]=='smaller'


def test_lower_one_does_not_unlock_a_quantity_request():
    # "the lower one" names a site; it does not authorise "how much lower".
    assert decompose('North and South: how much lower is the lower one?')[0]=='ask'
    assert decompose('North and South: the lower reading and the gap.')[0]=='ask'


def test_comparison_of_the_smaller_site_stays_out_of_scope():
    assert decompose('Compare the smaller site between North and South.')[0]=='ask'
    assert decompose('North and South: compare the lower site.')[0]=='ask'
