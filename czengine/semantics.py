"""Semantic classes for Cortex Zero request interpretation.

The design principle: a closed vocabulary cannot be enumerated to completeness,
so the engine stops enumerating words and starts classifying them. A token is
assigned a semantic class by an explicit, inspectable rule, and a request is
interpreted as a structure over those classes.

Three kinds of class exist here.

*STRUCTURAL* classes carry grammatical meaning but do not change which output
is requested: determiners, conjunctions, prepositions, auxiliaries, pronouns,
politeness markers. These are open: any token whose class cannot be ruled out
as operational may fill them, because a structural slot cannot change the
answer.

*OPERATIONAL* classes change the requested output: the difference magnitude,
the lower-site name, the pair of readings, the choice between output kinds.
These must be positively recognised. An unrecognised token is never assumed
to be one of them.

*REFUSAL* classes make a request out of scope: negation, unsupported
attributes, unsupported arithmetic, signed and directional comparisons,
yes/no propositions. These are closed and small, because they are the
protections.

An unknown token is classified from the distribution of the sentence around it:
a token that sits in a request slot and is not in any refusal class is treated
as a request marker (people ask with verbs the designer never anticipated);
a token that modifies a known output noun is treated as a modifier;
a token in the object slot of a request is only accepted when the output it
modifies is already known. Every decision is recorded in the trace.
"""
from dataclasses import dataclass, field
import re

# ---------------------------------------------------------------- refusal sets
NEGATION = set('not no never without exclude avoiding omit except nor neither cannot cant dont don’t'.split())
UNSUPPORTED_ATTRIBUTE = set('quality price cost value-worth preference trust reputation importance relevance risk popularity fairness accuracy confidence'.split())
UNSUPPORTED_ARITHMETIC = set('average mean median sum total ratio percentage percent proportion share rate factor quotient'.split())
SIGNED_OR_DIRECTIONAL = set('bigger greater larger higher more most exceeds exceed exceeds? beats beat superior above'.split())
COMPARATIVE_DIRECTION = set('bigger greater larger higher more most exceeds exceed above'.split())

# ------------------------------------------------------------- structural sets
DETERMINER = set('the a an each every both all their its his her our your this that these those'.split())
CONJUNCTION = set('and plus alongside together with also then additionally furthermore moreover'.split())
PREPOSITION = set('of for between among within from in on at to by about concerning regarding across through against versus vs'.split())
AUXILIARY = set('is are was were be been being do does did can could would shall should may might must'.split())
PRONOUN = set('they them their theirs it its he she his her we us our you your i me myself itself'.split())
POLITENESS = set('please kindly just now quickly quickly-please sorry'.split())
FILLER = set('d right now today currently here there again once more'.split())

# ----------------------------------------------------------- operational stems
# The difference magnitude. Words are stems: matching is on a normalised form so
# that inflections (difference/differences/differing) land in one class.
GAP_STEMS = set('gap difference differ differs differing apart distance separation separated separate separates separating '
                 'spread disparity discrepancy divergence interval magnitude delta offset discrepancy unequal disparity'.split())
# The pair of readings.
VALUE_STEMS = set('value values reading readings figure figures number numbers amount amounts quantity quantities '
                  'measurement measurements count counts level levels score scores size sizes measure measures'.split())
# The lower site: the name of the record with the smaller reading.
LOWER_STEMS = set('lower lower-value smaller smaller-value least lesser lowest fewest minimal minimum smallest '
                   'less low'.split())
# The upper site: used only to detect a request the engine cannot satisfy.
UPPER_STEMS = set('higher larger greatest largest biggest maximum highest most more'.split())

# Request markers. This list is intentionally short: a request marker is not
# required to be known, because a request marker cannot change the output.
REQUEST_MARKERS = set('give show tell provide report list state return display quote supply print present output '
                      'calculate compute quantify determine find measure work need want know say specify indicate '
                      'establish ascertain assess estimate evaluate resolve judge rank classify enumerate identify '
                      'interpret describe decide choose select pick obtain derive work-out'.split())

STOPWORDS = DETERMINER | CONJUNCTION | PREPOSITION | AUXILIARY | PRONOUN | POLITENESS | FILLER | NEGATION


def stem(word):
    """Normalise an inflected token to a class stem."""
    w=word.lower()
    for suffix in ('ings','ing','edly','edly','ed','es','s'):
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
