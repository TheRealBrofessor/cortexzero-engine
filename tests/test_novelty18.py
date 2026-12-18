"""The novelty gate must reject contaminated draws and pass clean ones."""
import json
from pathlib import Path
from bench.novelty18 import analyze,normalize,opening4


def pool_of(*forms):
    pool={}
    for form in forms: pool[normalize(form)]={'prior'}
    return pool


def test_normalize_is_entity_independent():
    assert normalize('{A} and {B}?')==normalize('North and South?')
    assert normalize('{A} and {B}?')==normalize('Red and Blue?')
    assert normalize('What is the gap between {A} and {B}?')=='what is the gap between aa and bb'


def test_opening4():
    assert opening4('a b c d e')=='a b c d'
    assert opening4('a b')=='a b'


def test_exact_duplicate_is_rejected():
    items=[dict(id='Q1',kind='gap',q='What is the gap between {A} and {B}?'),
           dict(id='Q2',kind='smaller',q='Name the lower of {A} and {B}.')]
    report=analyze(items,pool_of('What is the gap between North and South?'),primary=True)
    assert not report['passed']
    assert any('exact normalized duplicates' in r for r in report['reasons'])


def test_exact_duplicate_in_targeted_stratum_is_named():
    items=[dict(id='Q1',kind='gap',q='What is the gap between {A} and {B}?')]
    report=analyze(items,pool_of('What is the gap between North and South?'),primary=True)
    assert any('targeted stratum' in r for r in report['reasons'])


def test_near_duplicate_share_is_rejected():
    items=[dict(id=f'Q{i}',kind='gap',q=f'Please compute the absolute difference between {{A}} and {{B}} now {i}')
           for i in range(12)]
    report=analyze(items,pool_of('Please compute the absolute difference between North and South now'),primary=True)
    assert any('near-duplicates' in r for r in report['reasons'])


def test_stratum_concentration_is_rejected():
    items=[dict(id=f'Q{i}',kind='gap',q=f'Unique phrasing number {i} about the two readings')
           for i in range(50)]
    items+=[dict(id=f'R{i}',kind='polar',q=f'Another distinct sentence variant {i} entirely')
            for i in range(20)]
    report=analyze(items,pool_of('something else entirely'),primary=True)
    assert any('above 40%' in r for r in report['reasons'])


def test_clean_draw_passes():
    items=[dict(id='Q1',kind='gap',q='Establish the separation separating {A} from {B}.'),
           dict(id='Q2',kind='polar',q='Does {A} exceed {B}?')]
    report=analyze(items,pool_of('What is the gap between North and South?'),primary=True)
    assert report['passed'],report['reasons']
