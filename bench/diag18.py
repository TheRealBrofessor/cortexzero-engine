"""Development diagnostic: compare variants per case and explain the differences."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bench.score13 import grade
from czengine.complete13 import decompose
from czengine.intent import interpret

if __name__=='__main__':
    root=Path(sys.argv[1]);folder=Path(sys.argv[2])
    data=json.loads((root/'questions.json').read_text())
    keys=json.loads((root/'oracle.json').read_text())
    variants=[p.stem for p in sorted(folder.glob('*.json')) if p.stem!='score']
    rows={v:{r['id']:r for r in json.loads((folder/(v+'.json')).read_text())['rows']} for v in variants}
    for item in data:
        i=item['id']; exp=keys[i]['outputs']
        line=[i,keys[i]['suite'],item['q']]
        for v in variants:
            d=rows[v][i]['decision']
            line.append(f'{v}:{grade(d,exp)}')
        if len({x.split(":")[1] for x in line[3:]})>1:
            print(' | '.join(str(x) for x in line))
            print('    baseline plan:',decompose(item['q'])[0],
                  '| intent:',sorted(interpret(item['q']).requested),
                  '| intent status:',interpret(item['q']).status,
                  '| exp:',sorted(exp))
            for v in variants:
                d=rows[v][i]['decision']
                print(f'    {v}: {d.get("status")} {sorted(d.get("outputs",{}))}')
