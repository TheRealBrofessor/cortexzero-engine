import pytest


def test_ambiguous_and_answerable():
    from bench.draw_guard13 import validate
    for kind,op in [('alternative','ask'),('polar','ask'),('name','smaller+values'),('numeric','gap')]:
        x=dict(id=1,q='From {A} to {B}',kind=kind,op=op,why='unit')
        validate(x)
        for change in [dict(q='{B} ... {A}'),dict(q='{A} {B} {A}'),dict(op='values'),dict(why=''),dict(id=True),dict(kind='unknown')]:
            with pytest.raises(ValueError): validate(dict(x,**change))


def test_reference_coverage():
    from bench.draw_guard13 import reference_set
    from bench.draw12 import normalize
    refs=reference_set()
    assert normalize('Give me the smaller site and the gap for {A} and {B}.') in refs
    assert normalize('Is the gap between {A} and {B} small?') in refs
    assert normalize('What is the gap and which site is smaller between {A} and {B}?') in refs
