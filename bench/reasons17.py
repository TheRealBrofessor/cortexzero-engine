"""Attribute each refusal to the exact rule that fired (R17 post-hoc diagnostic)."""
import json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from czengine.complete13 import (WORDS,GAPS,LOW,WEAK_GAP,WEAK_LOW,NAMES,QUANT,OPERANDS,
                                 PAIR_REQUEST,SITE_REQUEST,LOWER_ONE,BOTH,PLURAL,OUTPUT_CHOICE)

def reason(q):
    if len(q)>280 or not re.fullmatch(r"[A-Za-z\s’'.,?;:!–—-]+",q): return 'charset-or-length'
    text=' '.join(re.findall('[a-z]+',q.lower())); tokens=text.split(); bag=set(tokens)
    if bag-WORDS: return 'unknown-vocabulary:'+','.join(sorted(bag-WORDS))
    sites=[w for w in tokens if w in ('north','south')]
    if set(sites)!={'north','south'}: return 'site-set'
    stripped=re.sub(r'\bnorth and south\b',' ',text)
    stripped=re.sub(r'\bnorth or south\b',' ',stripped)
    remaining=[w for w in stripped.split() if w in ('north','south')]
    if remaining not in ([],['north','south']): return 'site-mention:'+','.join(remaining)
    signed=re.search(r'\bhow (?:much|many)\b',text)
    gap_words=bag&(GAPS|WEAK_GAP)
    if 'its' in bag or 'was' in bag or 'per' in bag: return 'prohibited-comparative'
    if 'than' in bag and not (gap_words and not signed and 'difference' in bag): return 'prohibited-comparative'
    if re.search(r'\b(?:first|second|third) (?:one|site|entity|value|reading)\b',text): return 'ordinal-selection'
    inverted=re.search(
        r'\b(?:is|are|was|were)\s+(?:it\s+)?(?:north\s+or\s+south|south\s+or\s+north)'
        r'(?:\s+\w+){0,3}?\s+(?:lower|smaller|lesser|lowest|smallest|minimum|fewest|least|minimal)\b',text)
    auxiliary=r'(?:is|are|do|does|has|have)\b'
    if not inverted and (re.search(r'(?:^|\b(?:and|plus|also|then) )'+auxiliary,text)
            or re.search(r'[.:;?!]\s*'+auxiliary,q,re.I)
            or re.match(r'^(?:(?:for|between|at) )?north and south '+auxiliary,text)):
        return 'polar-proposition'
    gap=bool(gap_words); lower=bool(bag&(LOW|WEAK_LOW))
    if (lower and not bag&NAMES and not SITE_REQUEST.search(text)
            and not LOWER_ONE.search(text) and not inverted): return 'lower-without-name-noun'
    if lower and re.search(r'\bhow (?:many|much) (?:less|fewer|lower|smaller)\b',text): return 'quantity-of-lower'
    primary=re.sub(r'(?<!what )\b(?:between|of|in|compare|comparing|do|are|their) (?:the )?(?:both|two|their|individual|recorded) '+QUANT+r'\b',' ',text)
    primary=re.sub(r'\b(?:smaller|lower|lesser|lowest) (?:recorded|actual|original|raw) '+QUANT+r'\b',' ',primary)
    if lower and 'by how much' in text: gap=True
    primary=OPERANDS.sub(' ',primary)
    values=bool(BOTH.search(primary) or PAIR_REQUEST.search(primary))
    if 'or' in bag and not (lower and tokens.count('or')==1 and 'north or south' in text): return 'output-alternative-or'
    if OUTPUT_CHOICE.search(text) and not (lower and tokens.count('or')==1 and 'north or south' in text): return 'output-choice'
    if (re.search(r'\b(?:the |its |a )?(?:lower|smaller|lesser|lowest) '+QUANT+r'\b',text)
            and not bag&{'which','who','name','identify','entity','site'} and not inverted): return 'lower-quantity-request'
    if lower and re.search(r'\b(?:and|also|plus|then) (?:give |report |show |state |tell me )?(?:the )?(?:smaller |lower )?(?:reading|value|amount|number)\b',text): return 'lower-reading-request'
    if gap and not bag&{'how','what','absolute','unsigned','calculate','compute','quantify','determine','find','give','tell','show','report','state','include','return','list','provide','get','say','display','specify','work','measure','need','want','difference','gap'}: return 'gap-without-magnitude-request'
    if not (gap or lower or values): return 'no-output-selected'
    return 'answerable'

if __name__=='__main__':
    qs={x['id']:x['q'] for x in json.load(open('fixture/questions.json'))}
    oracle=json.load(open('fixture/oracle.json'))
    rows={r['id']:r for r in json.load(open('results/repaired.json'))['rows']}
    out={}
    for i in sorted(oracle):
        st=rows[i]['decision'].get('status'); r=reason(qs[i])
        out[i]=dict(expected='answer' if oracle[i]['outputs'] else 'ask',status=st,reason=r)
        if st=='ask' and oracle[i]['outputs']: print(i,r,'|',qs[i])
    print(json.dumps(out,indent=1,sort_keys=True))
