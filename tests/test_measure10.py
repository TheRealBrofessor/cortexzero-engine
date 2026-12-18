import json
from bench.measure10 import load_items,ARMS

def test_load_strips_labels(tmp_path):
    p=tmp_path/'items.json';p.write_text(json.dumps([dict(key=['ask'],input=dict(id='Q0',q='q',rows=''))]))
    items=load_items(str(p))
    assert 'key' not in items[0]

def test_arms():
    assert ARMS==['concept','lfm-base','lfm-examples']
