"""Rescore synthetic decisions and exercise fresh reads, without a model."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from czengine.procedures import Memory
from czengine.adaptive import dispatch

ROOT = Path(__file__).resolve().parent


def replay():
    cases = {c['id']: c for c in json.loads((ROOT/'cases5.json').read_text())}
    rows = json.loads((ROOT/'decisions.json').read_text())
    methods = ['offline-local', 'lemonade-direct', 'lemonade-plan', 'inferssd-direct', 'inferssd-plan']
    expected = {(m, i) for m in methods for i in cases}
    if len(cases) != 18 or len(rows) != len(expected):
        raise ValueError('incomplete sample')
    correct = Counter()
    for row in rows:
        method = row['backend'] + '-' + row['mode']
        expected.remove((method, row['id']))
        gold = cases[row['id']]['labels']['expected']
        status = 'clarify' if gold == 'ASK' else 'answered'
        correct[method] += int(row['status'] == status and row['answer'] == gold)
    print('Original decisions / 18:', dict(correct))
    with TemporaryDirectory() as folder:
        note = Path(folder)/'inventory.md'
        db = Path(folder)/'memory.db'
        q = cases['R5-08']['q']
        alt = "What’s the shortfall at the less stocked site?"
        pair = ['X108', 'Y308']
        original = '\n'.join(cases['R5-08']['rows']) + '\n'
        note.write_text(original)
        for phrase in [q, alt]:
            Memory(db).approve(phrase, note, pair, 'topup', 34)
        times = []
        for i in range(100):
            note.write_text(original.replace('verified 52', f'verified {i}'))
            start = perf_counter_ns()
            decision = Memory(db).ask([q, alt][i % 2], note, pair, 'quantity')
            if not decision['validated']:
                raise RuntimeError(decision)
            tier, result = dispatch([], {}, 0, 1, q, [], evidence=decision)
            times.append((perf_counter_ns()-start)/1e6)
            if tier != 0 or result != (86-i if i <= 86 else i-86):
                raise RuntimeError('incorrect recomputation')
        note.write_text(original + 'Dadade X108 verified 70\n')
        if Memory(db).ask(q, note, pair, 'quantity')['status'] != 'conflict':
            raise RuntimeError('missed conflict')
        print(f'Reviewed regression: {len(times)} changes correct; conflict deferred; median {median(times):.3f} ms')


if __name__ == '__main__':
    replay()
