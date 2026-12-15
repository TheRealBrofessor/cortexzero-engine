"""Reconcile the rejected and accepted R17 draws against the gate and the manifest."""
import hashlib,json,sys
from pathlib import Path

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main(root):
    root=Path(root)
    rej=json.loads((root/'rejected'/'REJECTION.json').read_text())
    rej2=json.loads((root/'rejected'/'REJECTION2.json').read_text())
    assert digest(root/'rejected'/rej['source'])==rej['sha256'],'rejected digest'
    assert digest(root/'rejected'/rej2['source'])==rej2['sha256'],'rejected2 digest'
    assert rej['scored'] is False and rej2['scored'] is False
    accepted=digest(root/'source17c.json')
    assert accepted not in (rej['sha256'],rej2['sha256']),'accepted draw must differ from both rejected draws'
    print('rejected attempt 1:',rej['sha256'],'|',rej['reason'])
    print('rejected attempt 2:',rej2['sha256'],'|',rej2['reason'])
    print('accepted draw:     ',accepted)
    print('reconciliation OK: both rejected draws are archived, never scored, and differ from the accepted draw')
    return {'rejected_1':rej['sha256'],'rejected_2':rej2['sha256'],'accepted':accepted}

if __name__=='__main__': main(sys.argv[1])
