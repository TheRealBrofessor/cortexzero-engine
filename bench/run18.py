"""Run one R18 variant against a frozen fixture and record the rows."""
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bench.guard18 import run

if __name__=='__main__':
    root=Path(sys.argv[1]);variant=sys.argv[2];out=Path(sys.argv[3])
    result=run(root,variant)
    # The per-row wall-clock timing is not part of the deterministic result and
    # is recorded separately, so the decision rows replay byte-identically.
    for row in result['rows']: row.pop('ns',None)
    out.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    print(out,len(result['rows']))
