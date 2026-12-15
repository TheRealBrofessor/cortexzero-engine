import json,re,sys
from collections import Counter
from bench.result10 import grade
def norm(q):return tuple(re.findall('[a-z0-9]+',q.lower()))
if __name__=='__main__':
 items=json.load(open(sys.argv[1]));rows=list(map(json.loads,sys.stdin))
 gold={c['input']['id']:c for c in items}
 assert len(rows)==len(items)*3
 for r in rows:
  c=gold[r['id']];assert r['q']==c['input']['q'];r['ok']=grade(r['decision'],c['key'])
 for mode in sorted({r['mode'] for r in rows}):
  subset=[r for r in rows if r['mode']==mode]
  conf=Counter((gold[r['id']]['key'][1] if gold[r['id']]['key'][0]=='answer' else 'ask',r['accepted']) for r in subset)
  print(mode,'correct',sum(r['ok'] for r in subset),'of',len(subset),dict(conf))
  print(' wrong',[r['id'] for r in subset if r['decision']['status']=='answer' and not r['ok']])
  print(' unnecessary asks',[r['id'] for r in subset if r['decision']['status']=='ask' and not r['ok']])
  print(' blocked',[r['id'] for r in subset if r['proposal']!=r['accepted']])
