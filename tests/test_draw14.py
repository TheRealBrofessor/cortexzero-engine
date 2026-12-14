import pytest
from bench.draw14 import validate,layout,STRATA

def test_validate():
    x=dict(id=1,kind='gap',q='{A} and {B}',op='gap',why='w')
    validate(x)
    for change in [dict(q='{B} {A}'),dict(q='{A} {A} {B}'),dict(why=''),
                   dict(id=True),dict(kind='unknown'),dict(op='nope'),dict(q='{A} {B} {C}'),
                   dict(q='{A} and {B} '*100)]:
        with pytest.raises(ValueError): validate(dict(x,**change))
    validate(dict(x,op='ask',kind='alternative'))

def test_layout():
    plan=layout()
    assert len(plan)==48
    assert plan[0]==('alternative','ask') and plan[16]==('gap','gap')
    assert plan[-1]==('possessive','smaller+gap')
    assert sum(n for _,n,_ in STRATA)==48
