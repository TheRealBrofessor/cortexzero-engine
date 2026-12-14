"""Reject unsupported output forms before inference, evidence lookup or execution."""
import pytest
from czengine.complete13 import respond
from bench.study13 import setup


def no_dispatch(*args):
    pytest.fail('Unexpected dispatch on an unsupported request')


@pytest.mark.parametrize('q', [
    'State the smaller site for North and South or report the gap.',
    'Give the difference or the readings at North and South.',
    'Which has less, North or South, OR what is the difference?',
    'What is the difference for North or South?',
    'What is the gap or the difference between North and South?',
])
def test_output_alternatives_defer_before_dispatch(q):
    class NoApprovalLookup:
        execute = no_dispatch
    for opts in ({}, {'enumerate_only': True}, {'confirm_all': True}):
        assert respond(NoApprovalLookup(), q, no_dispatch, **opts)['status'] == 'ask'


@pytest.mark.parametrize('q,keys', [
    ('Which has less, North or South?', {'smaller'}),
    ('Name the smaller site, North or South, and give me the two values.', {'smaller','values'}),
    ('Which is smaller, North or South, and what is the gap?', {'smaller','gap'}),
    ('State the smaller site for North and South and report the gap.', {'smaller','gap'}),
])
def test_lower_site_choices_are_not_output_alternatives(tmp_path,q,keys):
    assert set(respond(setup(tmp_path),q)['outputs']) == keys


@pytest.mark.parametrize('q', [
    'Is the gap between North and South small?',
    'For North and South, is the difference large enough?',
    'Are the values for North and South far apart?',
    'Do North and South differ?',
    'Give both readings and is the gap large for North and South?',
    'North and South: is the gap big?',
    'Are North and South apart?',
    'Is there a difference between North and South?',
])
def test_boolean_is_not_a_number(tmp_path,q):
    policy = setup(tmp_path)
    assert respond(policy,q)['status']=='ask'
    assert respond(policy,q,no_dispatch,confirm_all=True)['status']=='ask'


@pytest.mark.parametrize('q', [
    'How large is the gap between North and South?',
    'For North and South, what is the difference?',
    'How far apart are North and South?',
    'By how much do North and South differ?',
    'What is the gap between North and South?',
])
def test_magnitude_remains_a_number(tmp_path,q):
    assert respond(setup(tmp_path),q)['outputs']=={'gap':[5,'units']}
