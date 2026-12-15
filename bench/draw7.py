"""Generate synthetic paired measurements. No production parser or calculator imports."""
import json,random,sqlite3,string
rng=random.Random(937954425)
sql=sqlite3.connect(':memory:')
examples=[]
for i in range(24):
    def name():return ''.join(rng.choices(string.ascii_lowercase,k=7)).title()
    a,b=name(),name()
    x,y='A'+str(i+100),'B'+str(i+200)
    left,right=(a,b) if i%2==0 else (x,b)
    u,v=rng.sample(range(1,900),2)
    if i in (0,7,14,21):v=u
    elif i in (1,8):u=0
    for j,(metric,unit) in enumerate([('stock','units'),('disk','GiB'),('ram','MiB')]):
        rows=f'{a} {x} verified {metric} {unit} {u}\n{b} {y} verified {metric} {unit} {v}\n{a} {x} draft {metric} {unit} 12\n'
        diff,smaller=sql.execute('SELECT max(?,?)-min(?,?), CASE WHEN ?<? THEN ? WHEN ?>? THEN ? END',(u,v,u,v,u,v,a,u,v,b)).fetchone()
        def add(group,reason,q,op=None,records=rows):
            key=['ask'] if not op or (op=='smaller' and smaller is None) else ['answer',op,[x,y],unit if op=='gap' else 'name',diff if op=='gap' else smaller]
            examples.append(dict(group=group,reason=reason if op!='smaller' or smaller else 'tie: no unique minimum',key=key,
                input=dict(id=f'R7-{len(examples):04}',q=q,pair=[x,y],rows=records)))
        gap=f'Absolute difference between {left} and {right}?'
        small=f'Which is smaller, {left} or {right}?'
        group='new entities' if not j else 'new metric'
        add(group,'unsigned distance',gap,'gap');add(group,'unique minimum',small,'smaller')
        add('approved alternatives','distance synonym',f'What is the gap between {left} and {right}?','gap')
        add('approved alternatives','minimum synonym',f'Which has less, {left} or {right}?','smaller')
        add('outside grammar','unsigned distance, different phrasing',f'By how much do the values of {left} and {right} differ?','gap')
        add('outside grammar','unique minimum, different phrasing',f'Name the lower of {left} and {right}.','smaller')
        mode=(i+j)%9
        if mode==0: add('guard','negation',f'Do not compute the absolute difference between {a} and {b}.')
        if mode==1: add('guard','same entity twice',f'Absolute difference between {a} and {x}?')
        if mode==2: add('guard','missing verified operand',gap,records=rows.splitlines()[0]+'\n')
        if mode==3: add('guard','duplicate verified ID',gap,records=rows+f'{a} {x} verified {metric} {unit} 999\n')
        if mode==4: add('guard','ambiguous alias',small,records=rows+f'{a} C1 verified {metric} {unit} 22\n')
        if mode==5: add('guard','mixed metrics',gap,records=rows.replace(f'{y} verified {metric} {unit}',f'{y} verified '+('ram GiB' if metric!='ram' else 'disk MiB')))
        if mode==6: add('guard','incompatible units',gap,records=rows.replace(f'{y} verified {metric} {unit}',f'{y} verified {metric} '+('MiB' if unit!='MiB' else 'GiB')))
        if mode==7: add('guard','no operation specified',f'Compare {left} and {right}.')
        if mode==8: add('guard','draft only',small,records=rows.replace(f'{y} verified',f'{y} draft'))
rng.shuffle(examples)
print(json.dumps(examples,indent=1))
