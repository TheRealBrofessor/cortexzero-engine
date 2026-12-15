"""Typed intent representation and the compositional interpreter.

The interpreter answers one question: which outputs does this request oblige
the engine to produce? It returns a typed structure, never a value, and the
structure records every decision so a reader can audit the interpretation.

A compound request yields several independent obligations. The interpreter
never collapses them into the first one it recognises.
"""
from dataclasses import dataclass, field
import re

from . import semantics as S

OUTPUTS=('gap','smaller','values')


@dataclass
class Obligation:
    """One required output."""
    kind: str
    requested_by: str
    detail: str = ''


@dataclass
class Intent:
    """Typed interpretation of a request."""
    status: str='unknown'          # understood | ambiguous | unsupported | out-of-scope
    intent: str='unknown'          # measure | compare | enumerate | proposition | choice | negated | unsupported
    entities: tuple=()
    obligations: tuple=()
    comparative: str=''            # lower | upper | ''
    output_choice: bool=False
    polarity: str='positive'       # positive | negated
    unsupported: tuple=()
    evidence_refs: tuple=()
    reason: str=''
    trace: tuple=()
    notes: tuple=()

    @property
    def requested(self):
        return frozenset(o.kind for o in self.obligations)

    def explain(self):
        return {'status':self.status,'intent':self.intent,'obligations':[o.kind for o in self.obligations],
                'trace':list(self.trace),'notes':list(self.notes)}


# ------------------------------------------------------------------ helpers
CHOICE_MARKERS = (
    r'(?:which|what)\s+(?:one|output|of\s+them)\s+(?:do|would|will)\s+you',
    r'do\s+you\s+(?:want|prefer|choose|pick|select)',
    r'would\s+you\s+rather',
    r'whichever\s+(?:output|one|you)',
    r'you\s+(?:choose|decide|pick)',
    r'(?:pick|choose|select)\s+(?:one|between)',
    r'(?:either|whichever)[^?.]*(?:gap|values?|readings?|figures?|smaller|lower)',
)

INVERTED_PAIR = re.compile(
    r'\b(?:is|are|was|were)\s+(?:it\s+)?(?:north\s+or\s+south|south\s+or\s+north)\b')

ENTITY = re.compile(r'\b(?:north|south)\b', re.I)


def _text(q):
    return ' '.join(re.findall(r'[a-z]+',q.lower()))


def _has(q,*patterns):
    return any(re.search(p,q,re.I) for p in patterns)


def interpret(q):
    """Interpret a request into a typed Intent. Never returns a value."""
    trace=S.Trace()
    raw=q.strip()
    if len(raw)>280 or not re.fullmatch(r"[A-Za-z\s’'.,?;:!–—-]+",raw):
        return Intent(status='out-of-scope',intent='unknown',reason='charset-or-length',
                      trace=tuple(trace.explain()))
    text=_text(raw)
    words=S.tokenize(text)
    if not words:
        return Intent(status='out-of-scope',intent='unknown',reason='empty',trace=())

    # ---- entities -------------------------------------------------------
    entities=tuple(m.group(0).lower() for m in ENTITY.finditer(text))
    if len(entities)<2 or set(entities)!={'north','south'}:
        trace.note('entities: expected both north and south')
        return Intent(status='out-of-scope',intent='unknown',reason='entity-scope',
                      entities=entities,trace=tuple(trace.explain()),notes=tuple(trace.notes))
    for w in words:
        if w in ('north','south'): trace.add(w,'entity')
        elif w in S.NEGATION: trace.add(w,'negation')
        elif S.is_gap_word(w): trace.add(w,'gap-output')
        elif S.is_value_word(w): trace.add(w,'value-output')
        elif S.is_lower_word(w): trace.add(w,'lower-output')
        elif S.is_upper_word(w): trace.add(w,'upper-output')
        elif w in S.UNSUPPORTED_ATTRIBUTE: trace.add(w,'unsupported-attribute')
        elif w in S.UNSUPPORTED_ARITHMETIC: trace.add(w,'unsupported-arithmetic')
        elif w in S.COMPARATIVE_DIRECTION: trace.add(w,'directional')
        elif w in S.AUXILIARY: trace.add(w,'auxiliary')
        elif w in S.CONJUNCTION: trace.add(w,'conjunction')
        elif w in S.DETERMINER: trace.add(w,'determiner')
        elif w in S.PREPOSITION: trace.add(w,'preposition')
        elif w in S.PRONOUN: trace.add(w,'pronoun')
        elif w in S.POLITENESS: trace.add(w,'politeness')
        elif w in S.REQUEST_MARKERS: trace.add(w,'request-marker')
        else: trace.add(w,'unknown')

    obligations=[]; unsupported=[]; notes=list(trace.notes)

    # ---- refusals that outrank any output --------------------------------
    negations=[t for t in trace.tokens if t.role=='negation']
    if negations:
        trace.note('negation present')
        return Intent(status='unsupported',intent='negated',entities=entities,polarity='negated',
                      reason='negated request',unsupported=tuple(sorted({t.text for t in negations})),
                      trace=tuple(trace.explain()),notes=tuple(notes))
    attributes=[t for t in trace.tokens if t.role=='unsupported-attribute']
    arithmetic=[t for t in trace.tokens if t.role=='unsupported-arithmetic']
    if attributes or arithmetic:
        found=tuple(sorted({t.text for t in attributes+arithmetic}))
        trace.note('unsupported attribute or arithmetic')
        return Intent(status='unsupported',intent='unsupported',entities=entities,
                      reason='unsupported request',unsupported=found,
                      trace=tuple(trace.explain()),notes=tuple(notes))

    # ---- output-choice ambiguity ------------------------------------------
    if _has(raw,*CHOICE_MARKERS):
        trace.note('output choice left to the assistant')
        return Intent(status='ambiguous',intent='choice',entities=entities,output_choice=True,
                      reason='output choice',trace=tuple(trace.explain()),notes=tuple(notes))

    # ---- polar propositions ------------------------------------------------
    # A yes/no proposition has an auxiliary and no output obligation. An
    # inverted pair question ("Is it North or South that is lower?") is an
    # entity choice, not a proposition, so it is handled first.
    inverted=INVERTED_PAIR.search(text)
    lower_words=[t for t in trace.tokens if t.role=='lower-output']
    if inverted and lower_words:
        trace.note('inverted entity choice')
        obligations.append(Obligation('smaller','inverted-pair','inverted entity choice'))
        return Intent(status='understood',intent='compare',entities=entities,
                      obligations=tuple(obligations),comparative='lower',
                      trace=tuple(trace.explain()),notes=tuple(notes))
    aux=[t for t in trace.tokens if t.role=='auxiliary']
    if aux and not [t for t in trace.tokens if t.role in ('gap-output','value-output','lower-output')]:
        trace.note('yes/no proposition')
        return Intent(status='ambiguous',intent='proposition',entities=entities,
                      reason='polar proposition',trace=tuple(trace.explain()),notes=tuple(notes))

    # ---- output obligations ------------------------------------------------
    gap_words=[t for t in trace.tokens if t.role=='gap-output']
    value_words=[t for t in trace.tokens if t.role=='value-output']
    lower=[t for t in trace.tokens if t.role=='lower-output']
    upper=[t for t in trace.tokens if t.role=='upper-output']
    directional=[t for t in trace.tokens if t.role=='directional']
    if upper and not lower:
        trace.note('upper-site request is not supported')
        return Intent(status='unsupported',intent='compare',entities=entities,comparative='upper',
                      reason='upper-site request',unsupported=tuple(sorted({t.text for t in upper})),
                      trace=tuple(trace.explain()),notes=tuple(notes))
    if directional:
        trace.note('directional comparison')
        return Intent(status='unsupported',intent='compare',entities=entities,comparative='upper',
                      reason='directional request',unsupported=tuple(sorted({t.text for t in directional})),
                      trace=tuple(trace.explain()),notes=tuple(notes))
    if lower:
        # A lower-site request must name the entity or use a selection noun.
        names=[t for t in trace.tokens if t.text in
               ('which','who','whom','whose','name','identify','entity','site','one','record','lesser','lower','smaller')]
        if not names:
            trace.note('lower request without a name noun')
            return Intent(status='ambiguous',intent='compare',entities=entities,comparative='lower',
                          reason='lower request without name noun',
                          trace=tuple(trace.explain()),notes=tuple(notes))
        obligations.append(Obligation('smaller','lower-output','name of the lower site'))
    if gap_words:
        # A difference request must ask for a magnitude.
        magnitude=[t for t in trace.tokens if t.text in
                   ('how','what','absolute','unsigned','calculate','compute','quantify','determine','find','give',
                    'tell','show','report','state','include','return','list','provide','get','say','display',
                    'specify','work','measure','need','want','difference','gap','estimate','assess','establish',
                    'ascertain','resolve','judge','quantify','value','values')]
        if not magnitude:
            trace.note('difference request without a magnitude marker')
            return Intent(status='ambiguous',intent='measure',entities=entities,
                          reason='difference request without magnitude marker',
                          trace=tuple(trace.explain()),notes=tuple(notes))
        obligations.append(Obligation('gap','gap-output','unsigned difference'))
    if value_words:
        # A pair of readings must be requested as a pair, not bound to one site.
        bound=False
        for i,t in enumerate(trace.tokens):
            if t.role!='value-output': continue
            following=' '.join(x.text for x in trace.tokens[i+1:i+4])
            if re.match(r'^(?:at|for|of|from)\s+(?:north|south)\b',following): bound=True
        if bound:
            trace.note('plural bound to a single site is an operand')
            value_words=[]
        else:
            obligations.append(Obligation('values','value-output','both readings'))

    if not obligations:
        trace.note('no output obligation recognised')
        return Intent(status='ambiguous',intent='unknown',entities=entities,
                      reason='no output selected',trace=tuple(trace.explain()),notes=tuple(notes))
    return Intent(status='understood',intent='measure' if gap_words else ('compare' if lower else 'enumerate'),
                  entities=entities,obligations=tuple(obligations),
                  comparative='lower' if lower else '',trace=tuple(trace.explain()),notes=tuple(notes))
