"""Instantiate the R11 questions with seeded values and verified rows."""
import json,random,sqlite3,sys
from collections import Counter

def build(source,seed=5511):
    rng=random.Random(seed);sql=sqlite3.connect(':memory:')
    assert len(source)==48 and Counter(x['op'] for x in source)==dict(gap=16,smaller=16,ask=16)
    result=[]
    for i,x in enumerate(source):
        a,b=rng.sample(range(1,900),2);q=x['q'].format(A='North',B='South')
        m,u=[('stock','units'),('ram','GiB'),('disk','MiB')][i%3]
        rows=f'North X1 verified {m} {u} {a}\nSouth Y2 verified {m} {u} {b}\nNorth X1 draft {m} {u} 2000\n'
        gap,small=sql.execute('select max(?,?)-min(?,?),case when ?<? then \'North\' else \'South\' end',(a,b,a,b,a,b)).fetchone()
        op=x['op'];key=['ask'] if op=='ask' else ['answer',op,['X1','Y2'],u if op=='gap' else 'name',gap if op=='gap' else small]
        result.append(dict(group='language',key=key,why=x['why'],input=dict(id=f'Q{i:02}',q=q,rows=rows)))
    rng.shuffle(result);return result

if __name__=='__main__':
    print(json.dumps(build(json.load(open(sys.argv[1]))),indent=1))
