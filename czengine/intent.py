"""Typed intent representation and the compositional interpreter.

The interpreter answers one question: which outputs does this request oblige
the engine to produce? It returns a typed structure, never a value, and the
structure records every decision so a reader can audit the interpretation.

A compound request yields several independent obligations. The interpreter
never collapses them into the first one it recognises.

Classification is distributional where it can be. An unrecognised token in the
request slot is a request marker, because a request marker cannot change which
output is requested. An unrecognised token next to a known output noun is a
modifier, because a modifier cannot change the output kind either. Only the
output kinds themselves must be positively recognised.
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
        return {'status':self.status,'intent':self.intent,
                'obligations':[o.kind for o in self.obligations],
                'trace':list(self.trace),'notes':list(self.notes)}


# ------------------------------------------------------------------ patterns
CHOICE_MARKERS = (
    r'\b(?:which|what)\s+(?:one|output|of\s+them)\s+(?:do|would|will)\s+you\b',
    r'\bdo\s+you\s+(?:want|prefer|choose|pick|select)\b',
    r'\bwould\s+you\s+rather\b',
    r'\bwhichever\s+(?:output|one|you)\b',
    r'\byou\s+(?:choose|decide|pick)\b',
    r'\b(?:pick|choose|select)\s+(?:one|between)\b',
    r'\b(?:either|whichever)\b[^?.]*\b(?:gap|values?|readings?|figures?|smaller|lower)\b',
)

INVERTED_PAIR = re.compile(
    r'\b(?:is|are|was|were)\s+(?:it\s+)?(?:north\s+or\s+south|south\s+or\s+north)\b')

ENTITY = re.compile(r'\b(?:north|south)\b', re.I)
SITE_BOUND = re.compile(r'\b(?:at|for|of|from)\s+(?:north|south)\b')
PAIR_COORDINATOR = re.compile(r'\b(?:and|plus|alongside|together\s+with)\s+(?:the\s+)?'
                              r'(?:both|two|their|individual|respective|recorded|original|raw|current|actual|measured)?\s*'
                              r'(?:values?|readings?|figures?|numbers?|amounts?|quantities|measurements?|counts?|levels?|scores?|sizes?)\b')
# "or" between two different output kinds is an output choice, not a union.
OUTPUT_DISJUNCTION = re.compile(
    r'\b(?:gap|difference|distance|separation|spread|magnitude|interval|values?|readings?|figures?|numbers?|'
    r'amounts?|quantities|measurements?|smaller|lower|lesser)\b[^?.]{0,20}?\bor\b[^?.]{0,20}?'
    r'\b(?:gap|difference|distance|separation|spread|magnitude|interval|values?|readings?|figures?|numbers?|'
    r'amounts?|quantities|measurements?|smaller|lower|lesser)\b')


def _text(q):
    return ' '.join(re.findall(r'[a-z]+',q.lower()))


def _has(q,*patterns):
    return any(re.search(p,q,re.I) for p in patterns)


def _classify(words,trace):
    """Assign a role to every token using class membership, then positional repair."""
    roles=[]
    for w in words:
        if w in ('north','south'): role='entity'
        elif w in S.NEGATION: role='negation'
        elif S.is_gap_word(w): role='gap-output'
        elif S.is_value_word(w): role='value-output'
        elif S.is_lower_word(w): role='lower-output'
        elif S.is_upper_word(w): role='upper-output'
        elif w in S.UNSUPPORTED_ATTRIBUTE: role='unsupported-attribute'
        elif w in S.UNSUPPORTED_ARITHMETIC: role='unsupported-arithmetic'
        elif w in S.COMPARATIVE_DIRECTION: role='directional'
        elif w in S.POLAR_PREDICATE: role='polar-predicate'
        elif w in S.REASON_REQUEST: role='reason-request'
        elif w in S.SIGNED_REQUEST: role='signed-request'
        elif w in S.AUXILIARY: role='auxiliary'
        elif w in S.CONJUNCTION: role='conjunction'
        elif w in S.DETERMINER: role='determiner'
        elif w in S.PREPOSITION: role='preposition'
        elif w in S.PRONOUN: role='pronoun'
        elif w in S.POLITENESS: role='politeness'
        elif w in S.SELECTION: role='selection'
        elif w in S.KNOWN_MODIFIER: role='modifier'
        elif w in S.REQUEST_MARKERS: role='request-marker'
        else: role='unknown'
        roles.append(role)
    # A leading request verb is a request marker even when the same word can
    # also name a measurement ("Measure the gap", "Count the difference").
    for i,(w,role) in enumerate(zip(words,roles)):
        if i>1: break
        if role in ('value-output','gap-output','lower-output','upper-output') and w in S.REQUEST_MARKERS:
            roles[i]='request-marker'
    # Positional repair: an unknown token in the request slot is a request
    # marker; an unknown token directly before an output noun is a modifier.
    for i,(w,role) in enumerate(zip(words,roles)):
        if role!='unknown': continue
        before_output=any(roles[j] in ('gap-output','value-output','lower-output','upper-output')
                          for j in range(i+1,min(i+4,len(words))))
        after_output=any(roles[j] in ('gap-output','value-output','lower-output','upper-output')
                         for j in range(max(0,i-3),i))
        if i<=1 and not before_output:
            roles[i]='request-marker'
        elif before_output or after_output:
            roles[i]='modifier'
        else:
            roles[i]='filler'
    for w,role in zip(words,roles):
        trace.add(w,role)
    return roles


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

    entities=tuple(m.group(0).lower() for m in ENTITY.finditer(text))
    if len(entities)<2 or set(entities)!={'north','south'}:
        trace.note('entities: expected both north and south')
        return Intent(status='out-of-scope',intent='unknown',reason='entity-scope',
                      entities=entities,trace=tuple(trace.explain()),notes=tuple(trace.notes))
    roles=_classify(words,trace)

    def tokens_of(role):
        return [t for t in trace.tokens if t.role==role]

    notes=list(trace.notes)

    # ---- refusals that outrank any output --------------------------------
    negations=tokens_of('negation')
    if negations:
        trace.note('negation present')
        return Intent(status='unsupported',intent='negated',entities=entities,polarity='negated',
                      reason='negated request',unsupported=tuple(sorted({t.text for t in negations})),
                      trace=tuple(trace.explain()),notes=tuple(notes))
    signed=tokens_of('signed-request')
    if signed:
        trace.note('signed difference requested')
        return Intent(status='unsupported',intent='unsupported',entities=entities,
                      reason='signed request',unsupported=tuple(sorted({t.text for t in signed})),
                      trace=tuple(trace.explain()),notes=tuple(notes))
    restrictions=[t for t in trace.tokens if t.text in S.OUTPUT_RESTRICTION]
    if restrictions:
        trace.note('explicit output restriction')
        return Intent(status='unsupported',intent='unsupported',entities=entities,
                      reason='output restriction',unsupported=tuple(sorted({t.text for t in restrictions})),
                      trace=tuple(trace.explain()),notes=tuple(notes))
    reasons=tokens_of('reason-request')
    if reasons:
        trace.note('request for a reason')
        return Intent(status='unsupported',intent='unsupported',entities=entities,
                      reason='reason request',unsupported=tuple(sorted({t.text for t in reasons})),
                      trace=tuple(trace.explain()),notes=tuple(notes))
    attributes=tokens_of('unsupported-attribute')
    arithmetic=tokens_of('unsupported-arithmetic')
    if attributes or arithmetic:
        found=tuple(sorted({t.text for t in attributes+arithmetic}))
        trace.note('unsupported attribute or arithmetic')
        return Intent(status='unsupported',intent='unsupported',entities=entities,
                      reason='unsupported request',unsupported=found,
                      trace=tuple(trace.explain()),notes=tuple(notes))

    # ---- an unknown noun inside an attributive phrase ------------------------
    # "who trails between North and South in annual sales?" measures a dimension
    # the engine has no record of. A known output noun in the same position is
    # a modifier, not a dimension.
    attributive=None
    for i,t in enumerate(trace.tokens):
        if t.role not in ('unknown','filler'): continue
        if i==0: continue
        prev=trace.tokens[i-1]
        if prev.role!='preposition' or prev.text not in S.ATTRIBUTIVE_PREPOSITION: continue
        attributive=t
    if attributive is not None:
        trace.note('unknown noun in an attributive phrase')
        return Intent(status='unsupported',intent='unsupported',entities=entities,
                      reason='unknown attribute',unsupported=(attributive.text,),
                      trace=tuple(trace.explain()),notes=tuple(notes))

    # ---- output-choice ambiguity ------------------------------------------
    if _has(raw,*CHOICE_MARKERS) or OUTPUT_DISJUNCTION.search(text):
        trace.note('output choice left to the assistant')
        return Intent(status='ambiguous',intent='choice',entities=entities,output_choice=True,
                      reason='output choice',trace=tuple(trace.explain()),notes=tuple(notes))

    gap_words=tokens_of('gap-output')
    value_words=tokens_of('value-output')
    lower=tokens_of('lower-output')
    upper=tokens_of('upper-output')
    directional=tokens_of('directional')
    polar_predicate=tokens_of('polar-predicate')
    auxiliary=tokens_of('auxiliary')

    # ---- inverted entity choice -------------------------------------------
    # "Is it North or South that is lower?" asks which one, not a yes/no
    # answer. It is handled before the proposition rule.
    if INVERTED_PAIR.search(text) and lower:
        trace.note('inverted entity choice')
        return Intent(status='understood',intent='compare',entities=entities,
                      obligations=(Obligation('smaller','inverted-pair','inverted entity choice'),),
                      comparative='lower',trace=tuple(trace.explain()),notes=tuple(notes))

    # ---- yes/no propositions -----------------------------------------------
    # An auxiliary with a polar predicate, or an auxiliary with no output
    # obligation at all, is a proposition rather than a request. An indefinite
    # pronoun ("is one lower?") asks about the pair without naming a
    # candidate, so it is a proposition too.
    # "one" is an indefinite pronoun when no selection noun introduces it
    # ("is one lower?"), and a selection noun when one does ("which is the
    # smaller one?").
    chooser=any(t.text in ('which','who','whom','name','identify','entity') for t in trace.tokens)
    indefinite=any(t.text=='one' for t in trace.tokens) and not chooser
    if auxiliary and (polar_predicate or indefinite
                      or not (gap_words or value_words or lower)):
        trace.note('yes/no proposition')
        return Intent(status='ambiguous',intent='proposition',entities=entities,
                      reason='polar proposition',trace=tuple(trace.explain()),notes=tuple(notes))

    # ---- out-of-scope comparisons -------------------------------------------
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

    obligations=[]
    if lower:
        # A lower-site request must name the entity or use a selection noun.
        names=[t for t in trace.tokens if t.role=='selection' or t.role=='modifier' and t.text in
               ('lower','smaller','lesser','lowest','smallest','minimum','minimal','least')]
        if not names:
            trace.note('lower request without a name noun')
            return Intent(status='ambiguous',intent='compare',entities=entities,comparative='lower',
                          reason='lower request without name noun',
                          trace=tuple(trace.explain()),notes=tuple(notes))
        obligations.append(Obligation('smaller','lower-output','name of the lower site'))
    if 'by how much' in text:
        gap_words=gap_words or [t for t in trace.tokens if t.role=='gap-output']
        if not gap_words:
            gap_words=[t for t in trace.tokens if t.role=='modifier']
    if gap_words:
        # A difference request must ask for a magnitude.
        magnitude=[t for t in trace.tokens if t.role in ('request-marker','selection','modifier')
                   and t.text not in ('lower','smaller','lesser','lowest','smallest','minimum','minimal','least')]
        # An elliptical request names the output without a verb: "the gap plus
        # the readings" or "gap and values". A determiner in front of the
        # output noun marks it, and so does a coordinated pair of output nouns.
        for i,t in enumerate(trace.tokens):
            if t.role=='determiner' and any(trace.tokens[j].role=='gap-output'
                                            for j in range(i+1,min(i+3,len(trace.tokens)))):
                magnitude.append(t)
        coordinated_outputs=any(
            trace.tokens[j].role=='gap-output' and trace.tokens[k].role=='value-output'
            and any(trace.tokens[m].role=='conjunction' for m in range(j+1,k))
            for j in range(len(trace.tokens)) for k in range(j+1,len(trace.tokens)))
        if coordinated_outputs:
            magnitude.append(trace.tokens[0])
        if not magnitude:
            trace.note('difference request without a magnitude marker')
            return Intent(status='ambiguous',intent='measure',entities=entities,
                          reason='difference request without magnitude marker',
                          trace=tuple(trace.explain()),notes=tuple(notes))
        obligations.append(Obligation('gap','gap-output','unsigned difference'))
    if value_words:
        # Classify every measurement noun separately. A measurement noun is a
        # request for the pair of readings only when nothing binds it to a
        # single record or to the inside of a comparison.
        pair=False
        for i,t in enumerate(trace.tokens):
            if t.role!='value-output': continue
            plural=t.text in S.VALUE_PLURAL
            compared=any(trace.tokens[j].text in S.COMPARISON_MARKER
                         for j in range(max(0,i-4),i))
            pair_modifier=any(trace.tokens[j].text in S.PAIR_MODIFIER
                              and all(trace.tokens[k].role in ('determiner','modifier')
                                      for k in range(j+1,i))
                              for j in range(max(0,i-3),i))
            quantified=any(trace.tokens[j].text in S.PAIR_QUANTIFIER
                            and all(trace.tokens[k].role in ('determiner','modifier')
                                    for k in range(j+1,i))
                            for j in range(max(0,i-3),i))
            compound=(any(trace.tokens[j].role=='gap-output' for j in range(max(0,i-2),i))
                      and not any(trace.tokens[j].role=='conjunction'
                                  for j in range(max(0,i-2),i)))
            following=' '.join(x.text for x in trace.tokens[i+1:i+5])
            match=SITE_BOUND.match(following)
            single_site=False
            if match:
                rest=following[match.end():]
                # Bound to exactly one record names one operand. Bound to the
                # pair ("at North and South") scopes the pair.
                single_site=not ('south' in rest or 'north' in rest)
            if compared and not compound:
                # "the gap between the two measured quantities at North and
                # South" names the operands of a comparison, not an output.
                pass
            elif pair_modifier or quantified:
                pair=True
            elif single_site:
                pass
            elif compound:
                # "gap size" is one thing: the magnitude of the gap.
                pass
            elif plural:
                pair=True
        if pair:
            obligations.append(Obligation('values','value-output','both readings'))
        else:
            trace.note('measurement noun does not request the pair')
            value_words=[]

    if not obligations:
        trace.note('no output obligation recognised')
        return Intent(status='ambiguous',intent='unknown',entities=entities,
                      reason='no output selected',trace=tuple(trace.explain()),notes=tuple(notes))
    intent='measure' if gap_words else ('compare' if lower else 'enumerate')
    return Intent(status='understood',intent=intent,entities=entities,obligations=tuple(obligations),
                  comparative='lower' if lower else '',trace=tuple(trace.explain()),notes=tuple(notes))
