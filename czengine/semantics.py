"""Semantic classes for Cortex Zero request interpretation.

The design principle: a closed vocabulary cannot be enumerated to completeness,
so the engine stops enumerating words and starts classifying them. A token is
assigned a semantic class by an explicit, inspectable rule, and a request is
interpreted as a structure over those classes.

Three kinds of class exist here.

*STRUCTURAL* classes carry grammatical meaning but do not change which output
is requested: determiners, conjunctions, prepositions, auxiliaries, pronouns,
selection nouns, politeness markers. These are open: an unrecognised token in
a structural slot cannot change the answer.

*OPERATIONAL* classes change the requested output: the difference magnitude,
the lower-site name, the pair of readings, the choice between output kinds.
These must be positively recognised. An unrecognised token is never assumed
to be one of them.

*REFUSAL* classes make a request out of scope: negation, unsupported
attributes, unsupported arithmetic, signed and directional comparisons,
yes/no propositions. These are closed and small, because they are the
protections.

An unknown token is classified from the distribution of the sentence around it:
a token in the imperative or interrogative request slot that is not in any
refusal class is a request marker, because a request marker cannot change the
output; a token that modifies a known output noun is a modifier; a token in
the object slot of a request is only accepted when the output it modifies is
already known. Every decision is recorded in the trace.
"""
from dataclasses import dataclass, field
import re

# ---------------------------------------------------------------- refusal sets
NEGATION = set('not no never without exclude excluding avoid avoiding omit omitting except nor neither cannot cant dont don’t skip skipping'.split())
UNSUPPORTED_ATTRIBUTE = set('quality price cost preference trust reputation importance relevance risk popularity fairness accuracy confidence'.split())
UNSUPPORTED_ARITHMETIC = set('average mean median sum total ratio percentage percent proportion rate factor quotient'.split())
COMPARATIVE_DIRECTION = set('bigger greater larger higher more most exceeds exceed above'.split())
POLAR_PREDICATE = set('zero equal equals equality same exceed exceeds exceed? differ differs different comparable equivalent'.split())
# A request for a reason cannot be satisfied by any numeric output.
REASON_REQUEST = set('why reason explanation rationale cause motive grounds justification explain describe'.split())
# A signed difference is a different quantity from the unsigned difference.
SIGNED_REQUEST = set('signed'.split())
# An explicit restriction on which outputs to return is a constraint the closed
# engine does not support: it cannot honour "name only" inside a compound
# request, and guessing would silently narrow the answer.
OUTPUT_RESTRICTION = set('only'.split())
# Prepositions that introduce an attributive phrase. An unknown noun inside one
# of these phrases names a dimension the engine cannot measure.
ATTRIBUTIVE_PREPOSITION = set('in within among about concerning regarding across through against per'.split())

# ------------------------------------------------------------- structural sets
DETERMINER = set('the a an each every both all their its his her our your this that these those'.split())
CONJUNCTION = set('and plus alongside together with also then additionally furthermore moreover'.split())
PREPOSITION = set('of for between among within from in on at to by about concerning regarding across through against versus vs'.split())
AUXILIARY = set('is are was were be been being do does did can could would shall should may might must'.split())
PRONOUN = set('they them their theirs it its he she his her we us our you your i me myself itself'.split())
POLITENESS = set('please kindly just now quickly sorry'.split())
FILLER = set('d right today currently here there again once more'.split())
SELECTION = set('which who whom whose name identify entity site one record'.split())
# Qualifiers that describe a record without naming a different dimension.
KNOWN_MODIFIER = set('measured recorded raw current actual individual respective stock verified registered observed '
                      'stated listed given available latest original previous whole entire complete full partial '
                      'respective corresponding correspond'.split())

# ----------------------------------------------------------- operational stems
# The difference magnitude. Words are stems: matching is on a normalised form so
# that inflections (difference/differences/differing) land in one class.
GAP_STEMS = set('gap difference differ differs differing apart distance separation separated separate separates separating '
                 'spread disparity discrepancy divergence interval magnitude delta offset unequal differential differentials '
                 'shortfall margin equalize equalise diverge diverging divergence'.split())
# The pair of readings.
VALUE_STEMS = set('value values reading readings figure figures number numbers amount amounts quantity quantities '
                  'measurement measurements count counts level levels score scores size sizes measure measures'.split())
# The pair of readings must be asked for with a plural noun or an explicit
# pair quantifier. "the lower reading" names one measurement; "the two
# readings" names the pair.
VALUE_PLURAL = set('values readings figures numbers amounts quantities measurements counts levels scores sizes'.split())
PAIR_QUANTIFIER = set('both two each'.split())
# Modifiers that make a plural measurement noun a request for the pair.
PAIR_MODIFIER = set('both two each individual respective all their complete full whole entire'.split())
# Words that introduce a comparison. A measurement noun inside the compared
# phrase is an operand, not a requested output.
COMPARISON_MARKER = set('between comparing compare against versus vs than'.split())
# The lower site: the name of the record with the smaller reading.
LOWER_STEMS = set('lower smaller least lesser lowest fewest minimal minimum smallest less low trails trailing behind '
                   'lags lagging shorter shortest lighter lightest beneath'.split())
# The upper site: used only to detect a request the engine cannot satisfy.
UPPER_STEMS = set('higher larger greatest largest biggest maximum highest most more'.split())

# Request markers. This list is intentionally short: a request marker is not
# required to be known, because a request marker cannot change the output.
REQUEST_MARKERS = set('give show tell provide report list state return display quote supply print present output '
                      'calculate compute quantify determine find measure work need want know say specify indicate '
                      'establish ascertain assess estimate evaluate resolve judge rank classify enumerate identify '
                      'interpret describe decide choose select pick obtain derive work-out share count'.split())

STOPWORDS = (DETERMINER | CONJUNCTION | PREPOSITION | AUXILIARY | PRONOUN | POLITENESS
             | FILLER | NEGATION | SELECTION)


def stem(word):
    """Normalise an inflected token to a class stem."""
    w=word.lower()
    for suffix in ('ings','ing','edly','ed','es','s'):
        if w.endswith(suffix) and len(w)-len(suffix)>=3:
            return w[:-len(suffix)]
    return w


def is_gap_word(word):
    w=word.lower()
    return w in GAP_STEMS or stem(w) in GAP_STEMS


def is_value_word(word):
    w=word.lower()
    return w in VALUE_STEMS or stem(w) in VALUE_STEMS


def is_lower_word(word):
    w=word.lower()
    return w in LOWER_STEMS or stem(w) in LOWER_STEMS


def is_upper_word(word):
    w=word.lower()
    return w in UPPER_STEMS or stem(w) in UPPER_STEMS


@dataclass(frozen=True)
class Token:
    text: str
    index: int
    role: str
    detail: str = ''


@dataclass
class Trace:
    """Per-token explanation of how the request was interpreted."""
    tokens: list=field(default_factory=list)
    notes: list=field(default_factory=list)

    def add(self,token,role,detail=''):
        self.tokens.append(Token(token,len(self.tokens),role,detail))

    def note(self,text):
        self.notes.append(text)

    def explain(self):
        return [f'{t.index}:{t.text}={t.role}'+(f'({t.detail})' if t.detail else '') for t in self.tokens]


def tokenize(text):
    return re.findall(r"[A-Za-z']+",text)
