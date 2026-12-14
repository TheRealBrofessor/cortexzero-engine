import pytest


M4 = 'Tell me the gap between North and South and give me each value.'
PAIR = 'What is the gap between North and South and which one is smaller?'
TRIPLE = 'For North and South, give both readings, the absolute difference, and the name of the smaller one.'


def test_contract():
    from czengine.complete13 import decompose
    assert decompose(M4)==('gap+values','local')
    assert decompose(PAIR)==('gap+smaller','local')
    assert decompose(TRIPLE)==('gap+smaller+values','local')
    assert decompose('Which has less, North or South?')==('smaller','local')
    assert decompose('Which trails, North or South?')==('smaller','resolve')
    for q in ['Which is smaller, North or South, and what is its value?',
              'Tell me the gap between North and South and rank them.',
              'Do not give me the gap between North and South.',
              'What is the difference in sales at North and South?',
              'Show North and South and its gap and total.',
              'Give the gap between South and North.',
              'What is the gap between North and North?',
              'Which is smaller, North or South, and give the ratio?',
              'Give me the gap between North and South and explain it.']:
        assert decompose(q)[0]=='ask',q

def test_snapshot_review(tmp_path):
    from czengine.complete13 import ReviewedBundle
    note=tmp_path/'ledger.md'
    note.write_text('North X1 verified stock units 3\nSouth Y2 verified stock units 8\n')
    b=ReviewedBundle(tmp_path/'test.db',note)
    assert b.execute('gap+values')['status']=='ask'
    demo={'gap':[5,'units'],'values':[[3,8],'units']}
    with pytest.raises(ValueError): b.review('gap+values',{'gap':[5,'units']})
    b.review('gap+values',demo)
    assert b.execute('gap')['status']=='ask'
    assert b.execute('gap+values')['outputs']==demo
    note.write_text('North X1 verified stock units 9\nSouth Y2 verified stock units 8\n')
    assert b.execute('gap+values')['outputs']=={'gap':[1,'units'],'values':[[9,8],'units']}
    b.revoke('gap+values')
    assert b.execute('gap+values')['status']=='ask'


def test_atomic_no_partial_on_tie_or_change(tmp_path):
    from czengine.complete13 import ReviewedBundle
    note=tmp_path/'ledger.md'
    note.write_text('North X1 verified stock units 3\nSouth Y2 verified stock units 8\n')
    b=ReviewedBundle(tmp_path/'test.db',note)
    b.review('gap+smaller',{'gap':[5,'units'],'smaller':['North','name']})
    for suffix in ('South Y2 verified stock units 3','South Y2 draft stock units 8',
                   'South Z2 verified stock units 8','South Y2 verified disk MiB 5',
                   'North X1 verified stock units 2'):
        note.write_text('North X1 verified stock units 3\n'+suffix+'\n')
        result=b.execute('gap+smaller')
        assert result['status']=='ask' and 'outputs' not in result

def test_fallback_only_with_valid_evidence(tmp_path):
    from czengine.complete13 import ReviewedBundle, respond
    note=tmp_path/'ledger.md'
    q='Which trails, North or South?'
    calls=[]
    def resolve(q):
        calls.append(q)
        return 'smaller'
    b=ReviewedBundle(tmp_path/'test.db',note)
    note.write_text('North X1 verified stock units 3\nSouth Y2 verified stock units 8\n')
    assert respond(b,q,resolve)['status']=='ask' and not calls
    b.review('smaller',{'smaller':['North','name']})
    assert respond(b,q,None)['status']=='ask'
    assert respond(b,q,resolve)['outputs']=={'smaller':['North','name']} and calls==[q]
    assert respond(b,q,lambda _: 'timeout')['status']=='timeout'
    assert respond(b,q,lambda _: 'invalid')['status']=='invalid'
    assert respond(b,q,lambda _: 'gap')['status']=='ask'
    def change(_):
        note.write_text('North X1 verified stock units 13\nSouth Y2 verified stock units 8\n')
        return 'smaller'
    assert respond(b,q,change)['outputs']=={'smaller':['South','name']}
    def revoke(_):
        b.revoke('smaller')
        return 'smaller'
    assert respond(b,q,revoke)['status']=='ask'
    assert respond(b,q,resolve)['status']=='ask' and calls==[q]

def test_proposal_is_complete_not_partial(tmp_path):
    from bench.study13 import setup,run_case,decode_response
    from bench.trial12 import WARM
    b=setup(tmp_path)
    class Proposal:
        def generate(self,**kw):
            assert 'verified stock' not in str(kw)
            return dict(model='CZ-LFM',choices=[dict(finish_reason='stop',message=dict(content='{"op":"gap"}'))])
    class Broken:
        def generate(self,**kw): raise TimeoutError
    x=dict(WARM,q=M4)
    answer=run_case('local',x,b,None)
    assert answer['decision']['outputs']=={'gap':[5,'units'],'values':[[3,8],'units']}
    assert answer['calls']==0
    assert run_case('confirm',x,b,Proposal())['decision']['status']=='ask'
    assert run_case('confirm',x,b,Broken())['decision']['status']=='timeout'
    for bad in ['{"op":"gap","op":"gap"}', '[]','{"op":"other"}', 'bad']:
        assert decode_response(dict(model='CZ-LFM',choices=[dict(finish_reason='stop',message=dict(content=bad))]))=='invalid'

def test_strict_score():
    from bench.score13 import grade, summarize
    gap=[0,'units']; small=['North','name']
    target={'gap':gap,'smaller':small}
    def answer(**kw):return dict(status='answer',ids=['X1','Y2'],outputs=kw)
    assert grade(answer(**target),target)=='good'
    assert grade(answer(gap=gap),target)=='partial'
    assert grade(answer(**target),{'gap':gap})=='extra'
    assert grade(answer(gap=[False,'units']),{'gap':gap})=='wrong'
    assert grade(answer(gap=gap),{})=='wrong'
    assert grade(dict(status='ask',outputs=target),{})=='wrong'
    assert grade(dict(status='ask'),{})=='clarified'
    assert grade(dict(status='ask'),target)=='miss'
    for status in ['timeout','error','invalid']:
        assert grade(dict(status=status),{})=='failure'
    with pytest.raises(ValueError):summarize([dict(id='1')]*2,{'1':{}})

def test_draw_isolated():
    from bench.draw13 import fixture, refs, normalize
    x,y=fixture('x','What is the difference between North and South?', 'gap+smaller+values', 18,21,'lab')
    assert set(x)=={'id','q','rows'}
    assert y['outputs']=={'gap':[3,'units'],'smaller':['North','name'],'values':[[18,21],'units']}
    assert normalize(M4) in refs()
    assert normalize('Which has less, {A} or {B}?') in refs()

def test_separate_review_and_outputs(tmp_path):
    from bench.study13 import setup
    from czengine.complete13 import decompose,respond
    b=setup(tmp_path)
    assert decompose('What is the extent of the difference between North and South?')==('gap','local')
    assert decompose('Which of North and South is smaller in magnitude?')==('smaller','local')
    assert decompose('For North and South, report the difference and the smaller value.')[0]=='ask'
    assert decompose('Give me the gap between North and South and the value of North.')[0]=='ask'
    assert decompose('What is the gap between North and South, and their actual readings?')[0]=='gap+values'
    assert decompose('How far apart are North and South and which has less?')[0]=='gap+smaller'
    assert decompose('Who is smaller between North and South?')[0]=='smaller'
    assert respond(b,M4,None)['outputs']=={'gap':[5,'units'],'values':[[3,8],'units']}
    assert respond(b,TRIPLE,None)['outputs']=={'gap':[5,'units'],'values':[[3,8],'units'],'smaller':['North','name']}

def test_no_comparison_as_value_request():
    from czengine.complete13 import decompose
    assert decompose('Which of North and South has the lower recorded value?')[0]=='smaller'
    assert decompose('How far apart are the measured values for North and South?')[0]=='gap'
    assert decompose('Give both current readings for North and South.')[0]=='values'
    assert decompose('For North and South, what are the two readings and the gap?')[0]=='gap+values'
    assert decompose('Tell me the smaller number between North and South.')[0]=='ask'
    assert decompose('Which has less, North or South, and by how much?')[0]=='gap+smaller'
    assert decompose('Which of North and South has less, and include its value.')[0]=='ask'
