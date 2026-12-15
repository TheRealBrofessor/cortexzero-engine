"""Score the R18 variants and produce the ablation table."""
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bench.guard18 import compare
from bench.score13 import grade


def transitions(a_rows,b_rows,keys):
    a={r['id']:r['decision'] for r in a_rows}; b={r['id']:r['decision'] for r in b_rows}
    out=[]
    for i in sorted(a):
        ga=grade(a[i],keys[i]['outputs']); gb=grade(b[i],keys[i]['outputs'])
        if ga!=gb: out.append(dict(id=i,suite=keys[i]['suite'],frm=ga,to=gb))
    return out


if __name__=='__main__':
    root=Path(sys.argv[1]);folder=Path(sys.argv[2]);variants=sys.argv[3:]
    report=compare(root,results={v:json.loads((folder/(v+'.json')).read_text()) for v in variants},
                   variants=variants)
    keys=json.loads((root/'oracle.json').read_text())
    rows={v:json.loads((folder/(v+'.json')).read_text())['rows'] for v in variants}
    report['transitions']={v:transitions(rows['A'],rows[v],keys) for v in variants if v!='A'}
    print(json.dumps(report,sort_keys=True,indent=1))
