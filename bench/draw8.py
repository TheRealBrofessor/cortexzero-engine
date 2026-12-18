import json,random,sqlite3,sys
from collections import Counter
rng=random.Random(8317)
source=json.load(open(sys.argv[1]));sql=sqlite3.connect(':memory:')
assert len({x['id'] for x in source})==len(source)==36
assert Counter(x['op'] for x in source)==dict(gap=12,smaller=12,ask=12)
result=[]
for i,x in enumerate(source):
    assert x['q'].count('{A}')==x['q'].count('{B}')==1 and x['q'].index('{A}')<x['q'].index('{B}')
    a,b=rng.sample(range(1,1000),2);q=x['q'].format(A='North',B='South')
    m,u=[('stock','units'),('ram','GiB'),('disk','MiB')][i%3]
    rows=f'North X1 verified {m} {u} {a}\nSouth Y2 verified {m} {u} {b}\nNorth X1 draft {m} {u} 2000\n'
    gap,small=sql.execute("select max(?,?)-min(?,?),case when ?<? then 'North' else 'South' end",(a,b,a,b,a,b)).fetchone()
    op=x['op'];key=['ask'] if op=='ask' else ['answer',op,['X1','Y2'],u if op=='gap' else 'name',gap if op=='gap' else small]
    result.append(dict(group='language',key=key,why=x['why'],input=dict(id=f'L{i:02}',q=q,rows=rows)))
for k in range(8):
    rows='North X1 verified stock units 14\nSouth Y2 verified stock units 28\n'
    reason=['conflict','missing','mixed metric','draft'][k%4]
    records=[rows+'North X1 verified stock units 16\n',rows.splitlines()[0]+'\n',rows.replace('Y2 verified stock units','Y2 verified disk GiB'),rows.replace('X1 verified','X1 draft')][k%4]
    q='Absolute difference between North and South?' if k<4 else 'Which is smaller, North or South?'
    result.append(dict(group='guard',key=['ask'],why=reason,input=dict(id=f'G{k}',q=q,rows=records)))
rng.shuffle(result);print(json.dumps(result,indent=1))
