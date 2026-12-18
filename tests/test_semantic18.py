"""Semantic dispatch must execute only what the request obliges."""
import pytest
from czengine.semantic13 import interpret_and_plan,plan_for
from czengine.intent import interpret


def test_plan_matches_obligations():
    assert plan_for(interpret('What is the gap between North and South?'))=='gap'
    assert plan_for(interpret('Which is smaller, North or South?'))=='smaller'
    assert plan_for(interpret('What are the values for North and South?'))=='values'
    assert plan_for(interpret('Give the difference and both readings for North and South.'))=='gap+values'
    assert plan_for(interpret('Name the lower site and the difference for North and South.'))=='gap+smaller'
    assert plan_for(interpret('Which is smaller and what is the gap and the numbers for North and South?'))=='gap+smaller+values'


def test_ambiguous_requests_plan_to_ask():
    assert plan_for(interpret('North and South: gap or values?'))=='ask'
    assert plan_for(interpret('North and South: is the gap zero?'))=='ask'
    assert plan_for(interpret('North and South: do not show the readings.'))=='ask'


def test_dispatch_refuses_a_partial_plan():
    from czengine.semantic13 import dispatch
    import tempfile
    from pathlib import Path
    from czengine.complete13 import ReviewedBundle
    with tempfile.TemporaryDirectory() as d:
        note=Path(d)/'ledger.md'
        note.write_text('North X1 verified stock units 3\nSouth Y2 verified stock units 8\n')
        policy=ReviewedBundle(Path(d)/'memory.db',note)
        policy.review('gap+values',{'gap':[5,'units'],'values':[[3,8],'units']})
        out=dispatch('Give the difference and both readings for North and South.',policy)
        assert out['status']=='answer'
        assert set(out['outputs'])=={'gap','values'}
