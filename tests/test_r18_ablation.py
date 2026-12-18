"""Each variant must be independently testable and the harness must pin them."""
import pytest
from bench.guard18 import build,run_case
from czengine.intent import interpret
from czengine.semantic13 import plan_for


def test_plan_variants_are_distinct():
    # A: baseline closed vocabulary. C: typed intent. E: both.
    assert plan_for(interpret('What is the gap between North and South?'))=='gap'
    assert plan_for(interpret('Give the difference and both readings for North and South.'))=='gap+values'
    assert plan_for(interpret('North and South: gap or values?'))=='ask'


def test_no_variant_makes_a_model_call(tmp_path):
    import tempfile
    from pathlib import Path
    data=[dict(id='Q1',q='What is the gap between North and South?',
               rows='North X1 verified stock units 3\nSouth Y2 verified stock units 8\n')]
    with tempfile.TemporaryDirectory() as td:
        policy=build(Path(td))
        for variant in ('A','B','C','D','E'):
            row=run_case(variant,data[0],policy)
            assert row['calls']==0
