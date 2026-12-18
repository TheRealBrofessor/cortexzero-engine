"""Check the ordering convention of the pair-of-readings output against the historical oracle."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))

STUDY=Path(__file__).resolve().parent.parent.parent.parent
for label,qp,kp in (('r13',STUDY/'round13'/'engine'/'bench'/'inputs13.json',STUDY/'round13'/'engine'/'bench'/'keys13.json'),
                    ('r15',STUDY/'round15'/'engine'/'fixture'/'questions.json',STUDY/'round15'/'engine'/'fixture'/'oracle.json'),
                    ('r17',STUDY/'round17'/'engine'/'fixture'/'questions.json',STUDY/'round17'/'engine'/'fixture'/'oracle.json')):
    if not qp.exists(): continue
    questions={x['id']:x for x in json.loads(qp.read_text())}
    keys=json.loads(kp.read_text())
    shown=0
    for i,q in questions.items():
        exp=keys[i]['outputs']
        if 'values' in exp:
            print(label,i,'|',q['q'])
            print('   expected values:',exp['values'])
            print('   rows:',q['rows'].replace('\n',' | '))
            shown+=1
            if shown>=2: break
