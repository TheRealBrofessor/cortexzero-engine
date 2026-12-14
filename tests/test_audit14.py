from bench.audit14 import grade,norm

def test_grade():
    assert grade(dict(status='ask'),{})=='clarified'
    assert grade(dict(status='ask',value=1),{})=='wrong'
    assert grade(dict(status='ask'),{'gap':[1,'units']})=='miss'
    assert grade(dict(status='answer',ids=['X1','Y2'],outputs={'gap':[1,'units']}),{'gap':[1,'units']})=='good'
    assert grade(dict(status='answer',ids=['X1','Y2'],outputs={'gap':[1,'units']}),{'gap':[2,'units']})=='wrong'
    assert grade(dict(status='answer',ids=['X1','Y2'],outputs={'gap':[1,'units']}),{'gap':[1,'units'],'values':[[1,2],'units']})=='partial'
    assert grade(dict(status='answer',ids=['X1','Y2'],outputs={'gap':[1,'units'],'values':[[1,2],'units']}),{'gap':[1,'units']})=='extra'

def test_norm():
    assert norm('{A} and {B}?')==norm('North and South?')
