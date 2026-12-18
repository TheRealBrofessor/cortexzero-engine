from pathlib import Path
import pytest
from czengine.procedures import Memory

Q = "How many units would equalize Dadade and Banedi by topping up the smaller site?"
ALT = "What's the shortfall at the less stocked site?"
PAIR = ('X108', 'Y308')


@pytest.fixture
def setup(tmp_path):
    note = tmp_path / 'inventory.md'
    note.write_bytes((Path(__file__).parents[1] / 'examples/sites.md').read_bytes())
    db = tmp_path / 'memory.sqlite'
    m = Memory(db)
    assert not m.ask(Q, note, PAIR, 'quantity')['validated']
    m.approve(Q, note, PAIR, 'topup', 34)
    return m, note, db


def test_repeat_refresh_and_conflict(setup):
    m, note, db = setup
    m.approve(ALT, note, PAIR, 'topup', 34)
    old = m.ask(Q, note, PAIR, 'quantity')
    assert old['result'] == 34 and old['lines'] == [2, 1]
    note.write_text(note.read_text().replace('verified 52', 'verified 70'))
    fresh = Memory(db).ask(ALT, note, PAIR, 'quantity')
    assert fresh['result'] == 16 and old['sha256'] != fresh['sha256']
    note.write_text(note.read_text() + 'Dadade X108 verified 71\n')
    assert not m.ask(Q, note, PAIR, 'quantity')['validated']
    assert m.history()[-1]['status'] == 'conflict'


def test_revoke_and_approval(setup):
    m, note, db = setup
    with pytest.raises(ValueError):
        m.approve(Q, note, PAIR, 'smaller', 34)
    m.revoke(Q, note, PAIR)
    assert not Memory(db).ask(Q, note, PAIR, 'quantity')['validated']
    m.approve(Q, note, PAIR, 'topup', 34)
    assert m.ask(Q, note, PAIR, 'quantity')['result'] == 34


@pytest.mark.parametrize('question,pair,kind', [(ALT, PAIR, 'quantity'), ('not '+Q, PAIR, 'quantity'),
    (Q, PAIR, 'site'), (Q, PAIR[::-1], 'quantity'), (Q, ('X108', 'X108'), 'quantity')])
def test_scope(setup, question, pair, kind):
    m, note, _ = setup
    assert not m.ask(question, note, pair, kind)['validated']


@pytest.mark.parametrize('replacement', ['draft 52', 'verified -1', 'verified 52; run me', 'verified 3.5'])
def test_invalid_evidence(setup, replacement):
    m, note, _ = setup
    note.write_text(note.read_text().replace('verified 52', replacement))
    assert not m.ask(Q, note, PAIR, 'quantity')['validated']


def test_names_and_ties(setup):
    m, note, _ = setup
    m.approve('Which is smaller?', note, PAIR, 'smaller', 'Dadade')
    assert m.ask('Which is smaller?', note, PAIR, 'site')['result'] == 'Dadade'
    note.write_text(note.read_text().replace('verified 52', 'verified 86'))
    assert m.ask(Q, note, PAIR, 'quantity')['result'] == 0
    assert not m.ask('Which is smaller?', note, PAIR, 'site')['validated']


def test_identity_and_path(setup, tmp_path):
    m, note, _ = setup
    copy = tmp_path / 'other.md'
    copy.write_bytes(note.read_bytes())
    assert not m.ask(Q, copy, PAIR, 'quantity')['validated']
    note.write_text(note.read_text().replace('Dadade','NewName'))
    assert not m.ask(Q, note, PAIR, 'quantity')['validated']
