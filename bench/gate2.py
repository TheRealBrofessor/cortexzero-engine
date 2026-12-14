"""Gate v2: refuse non-computable requests, keep difference vocabulary broad.

Authored against R10 development failures. Scored only on a fresh set.
"""
import re

REFUSE_ATTRS=set(("quality price cost relevance trust reputation importance significance preference "
"popularity risk usefulness desirability fairness safety maturity health impact likelihood confidence "
"performance efficiency value_when market_value benefit worth attractiveness engagement").split())
REFUSE_OPS=set(("relationship relation relations outcome result consequence impact significance ratio "
"proportion percent percentage combined together total sum product average signed negative directed better "
"best prefer preference higher larger greater biggest most maximum").split())
DIFF_NOUNS=set(("difference gap distance spread disparity separation interval magnitude delta offset "
"discrepancy apart separate separates separating differ").split())
AMBIGUOUS_NOUNS=set("spread interval separation distance offset discrepancy disparity".split())
MAG_MARKERS=set(("many much compute calculate determine numerical numeric absolute magnitude quantify measure "
"size amount number value how what").split())
LOWER_WORDS=set("lower smaller least lesser fewer minimum lowest smallest fewest less".split())
NAME_MARKERS=set(("which who name identify entity of two").split())
REQUEST_MARKERS=set("what which who how compute calculate determine give find tell".split())

def words(text):return re.findall('[a-z]+',text.lower())

def gate2(question,proposal):
    if proposal not in ('gap','smaller','ask'):return 'ask'
    bag=set(words(question))
    if bag&REFUSE_ATTRS or bag&REFUSE_OPS:return 'ask'
    if re.search(r"n[^a-z]t\b",question.lower()):return 'ask'
    lower=bag&LOWER_WORDS
    diff=bag&DIFF_NOUNS
    if lower:
        if bag&NAME_MARKERS:
            return 'smaller' if proposal=='smaller' else 'ask'
        return 'ask'
    if diff:
        if bag&AMBIGUOUS_NOUNS and not bag&MAG_MARKERS:return 'ask'
        if not bag&REQUEST_MARKERS and not bag&MAG_MARKERS:return 'ask'
        return 'gap' if proposal=='gap' else 'ask'
    return 'ask'
