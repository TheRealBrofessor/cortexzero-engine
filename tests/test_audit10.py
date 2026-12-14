import pytest
from bench.audit10 import norm

def test_norm():
    assert norm('A, b?')==('a','b')
    assert norm('X')==('x',)
