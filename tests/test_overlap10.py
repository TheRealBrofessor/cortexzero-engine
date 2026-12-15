from bench.overlap10 import norm,references

def test_norm():
    assert norm('A, b?')==('a','b')

def test_references():
    seen=references()
    assert ('absolute','difference','between','north','and','south') in seen
