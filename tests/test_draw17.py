import pytest
from bench.draw17 import validate,layout,novelty_gate

def test_validate():
    x=dict(id=1,kind='gap',q='{A} and {B}',op='gap',why='w')
    validate(x)
    for change in [dict(q='{B} {A}'),dict(q='{A} {A} {B}'),dict(why=''),
                   dict(id=True),dict(kind='unknown'),dict(op='nope'),dict(q='{A} {B} {C}')]:
        with pytest.raises(ValueError): validate(dict(x,**change))

def test_layout():
    plan=layout()
    assert len(plan)==48
    assert plan[0][0]=='gap'
    assert plan[-1][0]=='inverted'

def test_novelty_gate_rejects_a_repeat(tmp_path):
    import json
    from bench.draw17 import STRATA
    kinds=[]
    for k,n,o in STRATA: kinds.extend([(k,o)]*n)
    items=[dict(id=i,kind=kinds[i-1][0],op=kinds[i-1][1],
                q='{A} and {B} variant number %d' % i,why='w') for i in range(1,49)]
    # one item repeats a prompt that certainly exists in the reference pool
    items[0]=dict(id=1,kind=kinds[0][0],op=kinds[0][1],
                  q='What is the difference between {A} and {B}?',why='w')
    src=tmp_path/'src.json';src.write_text(json.dumps(items))
    with pytest.raises(SystemExit) as exc:
        novelty_gate(src,None)
    assert 'REJECTED' in str(exc.value)
