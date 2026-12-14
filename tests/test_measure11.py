import json
from bench.measure11 import load_items,ARMS

def test_load_strips_labels(tmp_path):
    p=tmp_path/'items.json';p.write_text(json.dumps([dict(key=['ask'],input=dict(id='Q0',q='q',rows=''))]))
    assert 'key' not in load_items(str(p))[0]

def test_arms():
    assert ARMS==['concept','lfm-base','lfm-examples']
