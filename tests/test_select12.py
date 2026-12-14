import pytest
from bench import gate2


def test_unique_admissibility():
    from bench.select12 import eligible
    assert eligible('How great is the interval between North and South?') == 'gap'
    assert eligible('Which is smaller, North or South?') == 'smaller'
    assert eligible('What is the price difference between North and South?') == 'ask'
    assert eligible('Do not compute the gap between North and South.') == 'ask'
    assert eligible('What is the gap and which is smaller, North or South?') == 'ask'
    assert eligible('How much is the gap between North and West?') == 'ask'

def test_selective():
    from bench.select12 import route
    def fail(): raise AssertionError('not eligible for fallback')
    for q in ['Do not calculate the gap between North and South.', 'What is the quality difference between North and South?']:
        assert route('hybrid',q,fail) == ('ask',0)
    assert route('hybrid','Which is smaller, North or South?',fail) == ('smaller',0)
    q = 'How great is the interval between North and South?'
    for value in ['gap','ask','smaller','timeout','invalid','error']:
        assert route('hybrid',q,lambda:value) == ('ask' if value=='smaller' else value,1)
    assert route('direct',q,fail) == ('gap',0)
    assert route('concept',q,fail) == ('ask',0)
    assert route('model',q,lambda:'timeout') == ('timeout',1)

def test_scope_and_type():
    from bench.select12 import eligible
    for q in ['What is the gap between North and South in customer sentiment?',
              'Which is smaller between North and South in terms of staffing?',
              'What is the gap between North, South and East?',
              'What is the difference between North and South in July?',
              'What is the smaller value of North or South?',
              'Which of North or South is smaller and by how much?',
              'Which one is smaller, North or South, and tell me the sum?',
              'What is the difference between North and South in kilometers?']:
        assert eligible(q)=='ask',q

def test_runner_fails_closed(tmp_path):
    from bench.trial12 import run_case, setup
    policy = setup(tmp_path)
    spec = dict(id='s',q='How great is the interval between North and South?',
                rows='North X1 verified stock units 9\nSouth Y2 verified stock units 8\n')
    class Broken:
        def generate(self,**kw): raise TimeoutError
    class Bad:
        def generate(self,**kw): return {'model':'CZ-LFM','choices':[{'finish_reason':'stop',
            'message':{'content':'{"op":"ask","op":"ask"}'}}]}
    for b,err in [(Broken(),'timeout'),(Bad(),'invalid')]:
        row=run_case('hybrid',spec,policy,b)
        assert row['calls']==1 and row['decision']['status']==err
    assert run_case('direct',spec,policy,None)['decision']['value']==1
    spec['rows']+='South Y2 verified stock units 42\n'
    assert run_case('direct',spec,policy,None)['decision']['status']=='ask'

def test_scores_separate_failure_and_clarification():
    from bench.score12 import summarize
    key=['answer','gap',['X1','Y2'],'units',0]
    d=dict(status='answer',method='gap',ids=['X1','Y2'],unit='units',value=0)
    ex=[(key,d),(key,dict(d,value=False)),(key,dict(status='ask')), (['ask'],dict(status='ask')),
        (['ask'],d)]+[(['ask'],dict(status=s)) for s in ('invalid','timeout','error')]
    rows=[dict(id=i,decision=b,calls=0,ns=500,model_ns=0) for i,(_,b) in enumerate(ex)]
    keys={i:k for i,(k,_) in enumerate(ex)}
    r=summarize(rows,keys)
    assert (r['correct'],r['good'],r['wrong'],r['missed'],r['failures'])==(2,1,[1,4],[2],[5,6,7])
    with pytest.raises(ValueError): summarize(rows+[rows[0]],keys)
    with pytest.raises(ValueError): summarize(rows[:-1],keys)
    assert not r['pass']

def test_role_overlap_including_r11():
    from bench.draw12 import normalize, references
    assert normalize('Which has less, Red or Blue?') == normalize('Which has less, {A} or {B}?')
    assert normalize('Which has less, Red or Blue?') in references()
    assert normalize('What is the gap between North and South?') in references(11)
    assert normalize('What is the disparity between {A} and {B}?') in references(11)

def test_paired_ablation_records_one_model_invocation(tmp_path):
    from bench.trial12 import run_case, setup
    class LiveFixture:
        n=0
        def generate(self,**kw):
            self.n+=1
            return dict(model='CZ-LFM',choices=[dict(finish_reason='stop',message=dict(content='{"op":"gap"}'))])
    spec=dict(id='x',q='Do not give the gap between North and South.',
              rows='North X1 verified stock units 9\nSouth Y2 verified stock units 8\n')
    b=LiveFixture()
    row=run_case('model',spec,setup(tmp_path),b)
    assert row['decision']['status']=='ask' and row['calls']==b.n==1
    assert row['ablation']['raw']['value']==row['ablation']['model-v2']['value']==1
