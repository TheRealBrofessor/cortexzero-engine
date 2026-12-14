import pytest
from bench.intent8 import decode, intent, infer


def test_contrast():
    assert intent('What is the difference between North and South?', 'concept')=='gap'
    assert intent('Which is lower, North or South?', 'concept')=='smaller'
    assert intent('Do not tell me which is lower, North or South?', 'concept')=='ask'
    assert intent('Add North and South.', 'concept')=='ask'


def test_output():
    for op in ['gap','smaller','ask']:
        assert decode('{"op":"'+op+'"}')==op
    for text in ['[]','{}','{"op":"ask","op":"ask"}','{"op":"sum"}',None]:
        with pytest.raises((TypeError,ValueError)): decode(text)


def test_timeout():
    class Client:
        def generate(self,*a,**kw): raise TimeoutError()
    assert infer(Client(),'Compare North and South')['op']=='timeout'
