"""Reconcile the rejected and accepted R17 draws against the gate and the manifest."""
import hashlib,json,sys
from pathlib import Path

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main(root):
    root=Path(root)
    rej=json.loads((root/'rejected'/'REJECTION.json').read_text())
    assert digest(root/'rejected'/rej['source'])==rej['sha256'],'rejected digest'
    assert rej['scored'] is False
    accepted=digest(root/'source17b.json')
    assert accepted!=rej['sha256'],'accepted draw must differ from the rejected draw'
    print('rejected draw:',rej['sha256'],'|',rej['reason'])
    print('accepted draw:',accepted)
    print('reconciliation OK: the rejected draw was never scored and the accepted draw is a different file')
    return {'rejected':rej['sha256'],'accepted':accepted}

if __name__=='__main__': main(sys.argv[1])
