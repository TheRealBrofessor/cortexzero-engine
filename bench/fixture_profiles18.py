"""Show the R18 fixture profiles: three configurations, independent of the language.

The validation fixture rotates three profiles across the draw so the engine
cannot succeed through memorised entities or memorised numerical
relationships: ascending readings (North is lower), descending readings (South
is lower) and near-equal readings. The reported distribution proves the
draw actually contains all three, and the SQL oracle is what decides which
site is lower for each case.
"""
import json
import sys
from collections import Counter
from pathlib import Path


def main(root):
    root=Path(root)
    labels=json.loads((root/'oracle.json').read_text())
    profiles=Counter(v['profile'] for v in labels.values())
    lower=Counter(v['outputs']['smaller'][0] for v in labels.values()
                  if 'smaller' in v.get('outputs',{}))
    print('profiles:',dict(profiles))
    print('lower site distribution:',dict(lower))
    # confirm every answerable case has a non-degenerate answer
    degenerate=[i for i,v in labels.items()
                if 'gap' in v.get('outputs',{}) and v['outputs']['gap'][0]==0]
    print('zero-gap answerable cases:',degenerate)
    gaps=[v['outputs']['gap'][0] for v in labels.values() if v['outputs'] and 'gap' in v['outputs']]
    print('gap values: min',min(gaps),'max',max(gaps),'distinct',len(set(gaps)))
    values=[v['outputs']['values'][0] for v in labels.values() if v['outputs'] and 'values' in v['outputs']]
    distinct_pairs=len({tuple(x) for x in values})
    print('distinct value pairs:',distinct_pairs,'of',len(values))


if __name__=='__main__': main(sys.argv[1])
