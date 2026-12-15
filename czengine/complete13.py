"""Opt-in research controller. Only for a North/South two-row measurement ledger."""
from contextlib import closing
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sqlite3
from . import transfer

FIELDS = ('gap','smaller','values')
PLANS = tuple('+'.join(k for j,k in enumerate(FIELDS) if i & (1<<j)) for i in range(1,8))
ERRORS = ('timeout','error','invalid')
VERSION = sha256(Path(__file__).read_bytes()+transfer.VERSION.encode()).hexdigest()
GAPS = set('gap difference apart differ disparity distance delta separation spread separates separate separating discrepancy'.split())
LOW = set('lower smaller fewer least lesser less minimum smallest lowest fewest least minimal'.split())
# Require a second opinion on less literal expressions. Also benchmark direct admission.
WEAK_GAP = set('interval differential shortfall offset margin equalize equalise diverge'.split())
WEAK_LOW = set('trails trailing behind lags lagging lighter shortest shorter'.split())
QUANT = r'(?:values?|readings?|figures?|numbers?|amounts?|quantities|quantity|measurements?|counts?|levels?|scores?|sizes?|measure|measures)'
BOTH = re.compile(r'\b(?:(?:each|both|individual|respective|original|raw|actual|their|two|recorded) (?:of (?:their |the )?)?(?:individual |original |actual |raw |current |measured |recorded )?'+QUANT+r'|'+QUANT+r' (?:for|of|from) (?:each|both)|(?:list|show|give|report|return|state|provide|display|tell|include|print|quote|supply) (?:me )?(?:the )?(?:readings|values|amounts|figures|numbers|quantities|measurements|counts))\b')
NAMES = set('which who whom whose name identify choose pick select label tell indicate'.split())
# R15B: "the smaller one" / "the lower one" names the lower site without a
# selection noun. It is an unambiguous request for the lower site name.
# "the smaller site" is deliberately excluded: "compare the smaller site"
# is a comparison, not a name request, and must stay out of scope.
LOWER_ONE = re.compile(r'\b(?:the\s+)?(?:lower|smaller|lesser|lowest|smallest|minimum|fewest|least)\s+one\b')
# R16A: wording that hands the choice of output to the assistant.
OUTPUT_CHOICE = re.compile(
    r'\b(?:which|what)\s+(?:one|output|of\s+them)\s+(?:do|would|will)\s+you\b'
    r'|\bdo\s+you\s+(?:want|prefer|choose|pick|select)\b'
    r'|\bwould\s+you\s+rather\b'
    r'|\bwhichever\s+(?:output|one|you)\b'
    r'|\b(?:either)\s+(?:output|one)?\s*(?:of\s+)?(?:the\s+)?(?:gap|values|readings|figures|smaller|lower)\b'
    r'|\byou\s+(?:choose|decide|pick)\b'
    r'|\b(?:pick|choose|select)\s+(?:one|between)\b')
WORDS = set("""north south and or from between for of on at in as to out by the that those a an it this
they them their theirs record records whose whom whose
one two pair sites site entities entity side sides either vs versus compared with comparing compare
can you please i me could would kindly want need like d we also just only along plus together well too
know knows knowing state says say told tell telling report reports reported list lists listed show shows shown
compute computes computed calculate calculates calculated quantify quantifies quantified determine determines determined
find finds found specify specifies specified quote quotes quoted supply supplies supplied print prints printed
display displays displayed return returns returned complete completes completed full entire respective individual
correspond corresponds corresponding minimal minimum smallest least fewest lowest
are is does do has have was carries shows holds holds contains reports reads records registers sits comes
how much many what far large big small great wide size magnitude absolute unsigned numerical numeric exact
extent quantitative measure measured scale terms actual current raw individual original respective recorded each both
their its s per them separately respectively values value readings reading figures figure numbers number amounts
amount quantities quantity measurements measurement counts count levels level scores score sizes measures units
find get give calculate compute provide show display list report return state tell determine quantify work
include print indicate point quote supply specify say share write list display then first next finally followed
separately alongside together addition difference amount gap apart other lower smaller than difference enough
""".split()) | GAPS | LOW | WEAK_GAP | WEAK_LOW | NAMES


PLURAL = r'(?:values|readings|figures|numbers|amounts|quantities|measurements|counts|levels|scores|sizes)'
MODIFIERS = r'(?:(?:the|their|two|both|individual|current|actual|measured|recorded|original|raw|site) ){0,4}'
OPERANDS = re.compile(r'\b(?:between|comparing|compare) '+MODIFIERS+PLURAL+r'\b')
PAIR_REQUEST = re.compile(
    r'\b(?:what are|give(?: me)?|provide|report|list|show|state|return|display|and|plus) '
    +MODIFIERS+PLURAL+r'(?= (?:(?:(?:at|for|of|from|between) )?north and south|and|plus)\b|$)')
SITE_REQUEST = re.compile(
    r'\b(?:what is|give(?: me)?|provide|report|list|show|state|return|display|and|plus|gap|difference|gap size) '
    r'(?:the )?(?:(?:lower|smaller|lesser) site|site with the (?:lower|smaller|lesser) '
    r'(?:value|measurement|amount|reading|quantity|number))\b')


def decompose(q):
    reject=('ask','out-of-scope')
    if len(q)>280 or not re.fullmatch(r"[A-Za-z\s’'.,?;:!–—-]+",q):
        return reject
    text=' '.join(re.findall('[a-z]+',q.lower()))
    tokens=text.split(); bag=set(tokens)
    # R15C: a request may name both sites more than once when the repetition is
    # itself a pair or choice phrase ("who is lower, North or South?" after the
    # pair was already given). Any other extra site mention stays out of scope:
    # a reversed operand order ("South and North") or a single-site extra output
    # ("the reading at North") are different requests.
    sites=[w for w in tokens if w in ('north','south')]
    if bag-WORDS or set(sites)!={'north','south'}:
        return reject
    stripped=re.sub(r'\bnorth and south\b',' ',text)
    stripped=re.sub(r'\bnorth or south\b',' ',stripped)
    remaining=[w for w in stripped.split() if w in ('north','south')]
    if remaining not in ([],['north','south']):
        return reject
    # R16C: "than" is banned because it invites a signed comparison. A request
    # that also names a difference output and asks for no signed quantity is not
    # a signed comparison: "Whose North is lower than South, and what's the
    # difference?" asks for the unsigned difference and the lower site.
    signed=re.search(r'\bhow (?:much|many)\b',text)
    gap_words=bag & (GAPS|WEAK_GAP)
    if 'its' in bag or 'was' in bag or 'per' in bag:
        return reject
    if 'than' in bag and not (gap_words and not signed and 'difference' in bag):
        return reject
    if re.search(r'\b(?:first|second|third) (?:one|site|entity|value|reading)\b',text):
        return reject
    # A yes/no proposition cannot be answered by any reviewed numeric/name plan.
    # Reject the whole request even if one other clause could be executed.
    # Preserve the subject in “Which of North and South is smaller?”
    auxiliary = r'(?:is|are|do|does|has|have)\b'
    # R16B: an inverted question with two named candidates and a comparison
    # word is an entity choice, not a yes/no proposition: "Is it North or South
    # that is lower?" asks which one is lower. The candidate must be the site
    # pair itself; a yes/no question with no candidates stays out of scope.
    # R17B: the candidate pair and the comparison phrase are matched together.
    # "Is it North or South that has the smaller value?" is the same entity
    # choice as "Is it North or South that is lower?", not a yes/no proposition.
    # An inverted question with no comparison phrase stays out of scope.
    inverted=re.search(
        r'\b(?:is|are|was|were)\s+(?:it\s+)?(?:north\s+or\s+south|south\s+or\s+north)'
        r'(?:\s+\w+){0,3}?\s+(?:lower|smaller|lesser|lowest|smallest|minimum|fewest|least|minimal)\b',text)
    if (inverted and bag & (LOW|WEAK_LOW)
            and not re.search(r'\b(?:more|less|greater|bigger|larger|higher)\b',text)):
        # An inverted entity choice names its candidates, so it satisfies the
        # name requirement below and is not a yes/no proposition.
        inverted=True
    elif (re.search(r'(?:^|\b(?:and|plus|also|then) )' + auxiliary, text)
            or re.search(r'[.:;?!]\s*' + auxiliary, q, re.I)
            or re.match(r'^(?:(?:for|between|at) )?north and south ' + auxiliary, text)):
        return reject
    else:
        inverted=False
    gap=bool(bag & (GAPS|WEAK_GAP))
    lower=bool(bag & (LOW|WEAK_LOW))
    if (lower and not bag & NAMES and not SITE_REQUEST.search(text)
            and not LOWER_ONE.search(text) and not inverted):
        return reject
    if lower and re.search(r'\bhow (?:many|much) (?:less|fewer|lower|smaller)\b',text):
        return reject
    # Distinguish the objects of a comparison from a request to return both records.
    primary=re.sub(r'(?<!what )\b(?:between|of|in|compare|comparing|do|are|their) (?:the )?(?:both|two|their|individual|recorded) '+QUANT+r'\b',' ',text)
    primary=re.sub(r'\b(?:smaller|lower|lesser|lowest) (?:recorded|actual|original|raw) '+QUANT+r'\b',' ',primary)
    if lower and 'by how much' in text:
        gap=True
    primary=OPERANDS.sub(' ',primary)
    values=bool(BOTH.search(primary) or PAIR_REQUEST.search(primary))
    # R15A/R17A: a plural output noun that is not a site-bound operand is itself
    # a request for both readings, with or without a verb or coordinator.
    # "difference and values please." carries no verb; "and which values
    # correspond to each" and "and their complete readings" carry modifiers the
    # earlier coordination regex did not accept. A partial answer is unsafe, so
    # the plural must be recognised rather than silently dropped.
    # A plural bound to a single site ("the readings at North") is an operand,
    # not an output request, and must not satisfy this rule.
    SITE_BOUND=r'(?!\s+(?:at|for|of|from)\s+(?:north|south)\b)'
    if not values and (gap or lower) and re.search(r'\b'+PLURAL+SITE_BOUND+r'\b',primary):
        values=True
    # R15A: never answer a compound request partially. If a plural output noun is
    # coordinated with another output request but no values plan was selected,
    # abstain rather than returning a single field.
    if not values and (gap or lower) and re.search(
            r'\b(?:and|plus|also|with) (?:the )?(?:both |two |individual |respective )?'
            +PLURAL+SITE_BOUND+r'\b',primary):
        return reject
    # R15C: a bare plural output noun with no other output requested is a
    # request for both readings ("North and South readings.").
    if (not values and not gap and not lower
            and re.search(r'\b'+PLURAL+SITE_BOUND+r'\b',primary)
            and not re.search(r'\b(?:at|for|of|from) (?:north|south)\b',primary)):
        values=True
    # Only an entity choice can use "or"; output alternatives are not a union.
    if 'or' in bag and not (lower and tokens.count('or') == 1 and
                            'north or south' in text):
        return reject
    # R16A: a request that leaves the choice of output to the assistant is an
    # output alternative whatever wording carries it. "gap or values?" already
    # matches the rule above; this catches "which do you want?", "would you
    # rather", "either", "whichever" and similar. An entity choice between the
    # two sites is supported and must not be caught here.
    if OUTPUT_CHOICE.search(text) and not (lower and tokens.count('or') == 1 and
                                           'north or south' in text):
        return reject
    # R17B: in an inverted entity choice the comparison phrase describes which
    # candidate is lower; the user still wants the name, not the quantity.
    if (re.search(r'\b(?:the |its |a )?(?:lower|smaller|lesser|lowest) '+QUANT+r'\b',text)
            and not bag & {'which','who','name','identify','entity','site'} and not inverted):
        return reject
    if lower and re.search(r'\b(?:and|also|plus|then) (?:give |report |show |state |tell me )?(?:the )?(?:smaller |lower )?(?:reading|value|amount|number)\b',text):
        return reject
    if gap and not bag & {'how','what','absolute','unsigned','calculate','compute','quantify','determine','find','give','tell','show','report','state','include','return','list','provide','get','say','display','specify','work','measure','need','want','difference','gap'}:
        return reject
    outputs=tuple(k for k,flag in zip(FIELDS,(gap,lower,values)) if flag)
    if not outputs:
        return reject
    return '+'.join(outputs), 'resolve' if bag & (WEAK_GAP|WEAK_LOW) else 'local'

class Snapshot:
    """Feed transfer.evaluate one bounded, immutable copy instead of reopening the ledger."""
    def __init__(self,path):
        if not path.is_file() or path.is_symlink():
            raise ValueError('source')
        with path.open('rb') as stream:
            self.data=stream.read(1048577)
        if len(self.data)>1048576:
            raise ValueError('size')

    def is_file(self): return True
    def open(self,mode): return BytesIO(self.data)


def compute(note,plan):
    if plan not in PLANS:
        raise ValueError('plan')
    snap=Snapshot(note)
    row={}
    transfer.evaluate(snap,'gap',('north','south'),row)
    if row['ids']!=['X1','Y2'] or row['metric']!='stock' or row['unit']!='units':
        raise ValueError('scope')
    lines=snap.data.decode('ascii').splitlines()
    vals=[int(lines[i-1].split()[-1]) for i in row['lines']]
    output={}
    for part in plan.split('+'):
        if part=='gap': output[part]=[row['value'],row['unit']]
        elif part=='values': output[part]=[vals,row['unit']]
        elif part=='smaller':
            small={}
            transfer.evaluate(snap,'smaller',('north','south'),small)
            output[part]=[small['value'],small['unit']]
    return dict(status='answer',ids=row['ids'],lines=row['lines'],digest=row['digest'],outputs=output)


class ReviewedBundle(transfer.Policy):
    """Require independent approval of each whole bundle; never inherit single grants."""
    def _scope(self,plan):
        return json.dumps(['experimental-bundle13',str(self.note),'North:X1','South:Y2','stock:units',plan])

    def approve(self,*args,**kwargs):
        raise ValueError('use explicit bundle review')

    def review(self,plan,expected):
        row=compute(self.note,plan)
        if json.dumps(expected,sort_keys=True)!=json.dumps(row['outputs'],sort_keys=True):
            raise ValueError('demonstration mismatch')
        self._record(plan,'allow',dict(version=VERSION,digest=row['digest']))

    def execute(self,plan):
        try:
            with closing(sqlite3.connect(self.db,timeout=3)) as c,c:
                c.execute('BEGIN IMMEDIATE')
                auth=c.execute('SELECT id,status,detail FROM events WHERE scope=? ORDER BY id DESC LIMIT 1',
                               (self._scope(plan),)).fetchone()
                if not auth or auth[1]!='allow' or json.loads(auth[2])['version']!=VERSION:
                    return {'status':'ask','reason':'review'}
                return dict(compute(self.note,plan),approval=auth[0])
        except UnicodeError:
            return {'status':'ask','reason':'encoding'}
        except ValueError as exc:
            return {'status':'ask','reason':str(exc)}
        except (OSError,sqlite3.Error):
            return {'status':'error','reason':'storage'}

def respond(policy,q,resolve=None,*,enumerate_only=False,confirm_all=False):
    """A resolver may only confirm a proposal, never widen its output scope."""
    plan,route=decompose(q)
    if plan=='ask':
        return dict(status='ask',reason=route)
    if enumerate_only or (route=='local' and not confirm_all):
        return policy.execute(plan)
    if resolve is None:
        return dict(status='ask',reason='unresolved')
    before=policy.execute(plan)
    if before['status']!='answer':
        return before
    proposed=resolve(q)
    if proposed in ERRORS:
        return dict(status=proposed)
    if proposed!=plan:
        return dict(status='ask',reason='mismatch')
    return policy.execute(plan)
