"""Development regression: same reviewed example, changed state before dispatch."""
import json
import sys
import tempfile
from pathlib import Path
from time import perf_counter_ns
from statistics import median, stdev
from czengine import adaptive
from czengine.procedures import Memory

CASES = dict(same=34, replace=16, reverse=4, tie=0, conflict='defer', revoke='defer',
             question='defer', missing='defer', pair='defer', kind='defer', identity='defer', draft=34)


def correct(value, expected):
    return type(value) is type(expected) and value == expected


def trial(root, change, mode, times=None):
    q = 'How many units would equalize Dadade and Banedi by topping up the smaller site?'
    pair = ('X108', 'Y308')
    kind = 'quantity'
    note = root/'sites.md'
    text = 'Dadade X108 verified 52\nBanedi Y308 verified 86\n'
    note.write_text(text)
    m = Memory(root/'m.db')
    m.approve(q, note, pair, 'topup', 34)
    saved = m.ask(q, note, pair, kind)
    if saved['result'] != 34:
        raise RuntimeError('setup failed')
    if change in ('replace','reverse','tie'):
        note.write_text(text.replace('52',dict(replace='70',reverse='90',tie='86')[change]))
    elif change == 'conflict': note.write_text(text+'Dadade X108 verified 70\n')
    elif change == 'draft': note.write_text(text+'Dadade X108 draft 70\n')
    elif change == 'identity': note.write_text(text.replace('Dadade','Other'))
    elif change == 'revoke': m.revoke(q,note,pair)
    elif change == 'question': q = 'Which site needs more units?'
    elif change == 'kind': kind = 'site'
    elif change == 'pair': pair = pair[::-1]
    elif change == 'missing': note.unlink()
    elif change != 'same': raise ValueError(change)
    start = perf_counter_ns()
    try:
        if mode == 'snapshot':
            result = adaptive.dispatch([], {}, 0, 1, q, [], evidence=saved)[1]
        elif mode == 'fresh':
            decision = m.ask(q,note,pair,kind)
            result = decision['result'] if decision['status']=='answered' else 'defer'
        elif mode == 'current':
            try:
                result = adaptive.dispatch([], {}, 0, 1, q, [],
                    evidence=adaptive.Reviewed(m,note,pair,kind))[1]
            except adaptive.ReviewRequired:
                result = 'defer'
        else: raise ValueError(mode)
    finally:
        if times is not None: times.append(perf_counter_ns()-start)
    return result


def score(rows):
    if len(rows)!=len(CASES)*10 or {(r['case'],r['repeat']) for r in rows}!={(c,i) for c in CASES for i in range(10)}:
        raise ValueError('incomplete or duplicate trials')
    if len({r['mode'] for r in rows})!=1: raise ValueError('mixed modes')
    for case in CASES:
        if len({json.dumps(r['value']) for r in rows if r['case']==case})!=1: raise ValueError('unstable')
    first = [r for r in rows if not r['repeat']]
    wrong = [r['case'] for r in first if not correct(r['value'],CASES[r['case']])]
    times = [r['ns']/1e6 for r in rows]
    print(json.dumps(dict(mode=rows[0]['mode'], correct=len(first)-len(wrong), wrong=wrong,
        answers=sum(type(r['value']) is int for r in first), deferrals=sum(r['value']=='defer' for r in first),
        median_ms=median(times),sd_ms=stdev(times)),sort_keys=True))


if __name__=='__main__':
    mode = sys.argv[1]
    if mode=='score': score(json.load(open(sys.argv[2])))
    else:
        rows=[]
        with tempfile.TemporaryDirectory() as d:
            for repeat in range(-1,10):
                for case in CASES:
                    times=[]
                    value=trial(Path(d),case,mode,times)
                    if repeat>=0: rows.append(dict(case=case,mode=mode,repeat=repeat,value=value,ns=times[0]))
        print(json.dumps(rows,indent=1))
