"""Synthetic two-entity study. No production approvals or model-controlled actions."""
import re
from bench.gate2 import DIFF_NOUNS, LOWER_WORDS, gate2, words
from bench.intent8 import intent

# Conservative vocabulary, fixed on development language before the blind draw.
VOCABULARY = DIFF_NOUNS | LOWER_WORDS | set("""
    north south the a an of on in among from to with out and or vs versus against between by for
    comparing compared compare given at as their each these this that those same associated
    when you we i please can could kindly my me just only single one two both pair s
    is are do does has have having holds carries contains records comes shows reports sits reads lies
    what which who how far much many great big wide large small tell provide give show report return
    identify name find determine state indicate choose say pick select compute get calculate quantify
    amount amounts value values size sizes extent measured measurement measurements measure measures
    current reading readings number numbers scale terms count counts quantity quantities span numerical
    numeric absolute unsigned quantitative actual exact units apart entity entities side site level levels
    data figure figures recorded listed point points represents displays label labels item items result
""".split())

# V2 has a single candidate regardless of the proposer. Check this explicitly.
def only_v2(q):
    allowed = [op for op in ('gap', 'smaller') if gate2(q, op) == op]
    return allowed[0] if len(allowed) == 1 else 'ask'


def eligible(q):
    """Require a single computable target within the closed North/South fixture."""
    tokens = words(q)
    bag = set(tokens)
    if len(q) > 256 or [t for t in tokens if t in ('north', 'south')] != ['north', 'south']:
        return 'ask'
    if bag - VOCABULARY or not re.fullmatch(r"[A-Za-z'’,.:? !\-–—]+",q) or q.count('?') > 1:
        return 'ask'
    if bag & LOWER_WORDS and bag & {'many','much','number'}:
        return 'ask'
    if bag & LOWER_WORDS and bag & DIFF_NOUNS:
        return 'ask'
    op = only_v2(q)
    if op == 'smaller' and not bag & {'which','who','name','identify','pick','select'}:
        return 'ask'
    return op

OFFLINE = ('v2-only','concept-v2','concept','direct')
LIVE = ('model','hybrid')
ERRORS = ('invalid','error','timeout')


def route(arm,q,call):
    if arm not in OFFLINE+LIVE:
        raise ValueError(arm)
    if arm == 'v2-only':
        return only_v2(q),0
    if arm == 'concept-v2':
        return gate2(q,intent(q,'concept')),0
    target = eligible(q)
    if arm == 'direct':
        return target,0
    if arm != 'model':
        if target == 'ask':
            return 'ask',0
        proposal = intent(q,'concept')
        if proposal == target:
            return target,0
        if arm != 'hybrid' or proposal != 'ask':
            return 'ask',0
    value = call()
    return (value if value in ERRORS or value == target else 'ask'),1
