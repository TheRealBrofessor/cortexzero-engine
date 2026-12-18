"""Build the portable R18 evidence archive with a SHA-256 manifest.

The archive contains the frozen fixture, every policy's decision rows, the
repeated-run rows, the study score, the independent audit, the failure
attribution, the resource measurements, the regression replays, the gate log
with every rejected draw, and the reports. The manifest covers every file and
is verified on extraction.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
ENGINE=ROOT.parent
ROUND=ENGINE.parent


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def copy_tree(src,dst):
    shutil.copytree(src,dst,dirs_exist_ok=True)


def build(out,extra_dirs=()):
    out=Path(out)
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    (out/'engine'/'bench').mkdir(parents=True)
    (out/'engine'/'czengine').mkdir(parents=True)
    for rel in ('czengine/__init__.py','czengine/complete13.py','czengine/transfer.py',
                'czengine/semantics.py','czengine/intent.py','czengine/contract.py',
                'czengine/semantic13.py','czengine/contracts18.py',
                'czengine/procedures.py','short3.jinja'):
        src=ENGINE/rel
        if src.exists():
            dst=out/'engine'/rel
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(src,dst)
    bench_files=('guard18.py','run18.py','score18.py','audit18.py','novelty18.py','draw18.py',
                 'score13.py','score12.py','study13.py','trial12.py','select12.py','measure11.py',
                 'result10.py','intent8.py','transfer7.py','diag9.py','gate2.py','draw10.py',
                 'draw12.py','draw13.py','draw15.py','freeze10.py','freeze11.py','audit10.py',
                 'fixture18.py','fixture_dev18.py','fixture_profiles18.py','resource18.py',
                 'regression18.py','failures18.py','diag18.py','diag_regression18.py',
                 'diag_suites18.py','diag_language18.py','gate_log18.json','replay18.sh',
                 'PROTOCOL18.md','ARCHITECTURE.md','BASELINE.md','NOVELTY.md',
                 'RESOURCE_REPORT.md','RECONCILIATION.md','BENCHMARK.md','ABLATION.md','FAILURES.md',
                 'REGRESSION.md','REPORT.md')
    for name in bench_files:
        src=ENGINE/'bench'/name
        if src.exists(): shutil.copy2(src,out/'engine'/'bench'/name)
    for name in ('PROTOCOL18.md','ARCHITECTURE.md','BASELINE.md','NOVELTY.md',
                 'RESOURCE_REPORT.md','RECONCILIATION.md','BENCHMARK.md','ABLATION.md','FAILURES.md',
                 'REGRESSION.md','REPORT.md'):
        src=ENGINE/name
        if src.exists(): shutil.copy2(src,out/name)
    for name in ('dev','fixture','results','results-repeat','regression','gate_log'):
        src=ENGINE/name
        if src.exists(): copy_tree(src,out/'engine'/name)
    rejected=ROUND/'rejected'
    if rejected.exists(): copy_tree(rejected,out/'rejected')
    for name in ('AUTHOR_SPEC.md','REJECTION_BRIEF_attempt1.md','REJECTION_BRIEF_attempt2.md',
                 'REJECTION_BRIEF_attempt3.md','source18.json','source18b.json','source18c.json',
                 'source18d.json','dev18.json'):
        src=ROUND/name
        if src.exists(): shutil.copy2(src,out/name)
    for extra in extra_dirs:
        src=Path(extra)
        if src.exists(): copy_tree(src,out/src.name)
    files=sorted(p for p in out.rglob('*') if p.is_file() and p.name!='MANIFEST18.sha256.json')
    manifest={str(p.relative_to(out)):digest(p) for p in files}
    (out/'MANIFEST18.sha256.json').write_text(json.dumps(manifest,sort_keys=True,indent=1)+'\n')
    return manifest


def verify(root):
    root=Path(root)
    manifest=json.loads((root/'MANIFEST18.sha256.json').read_text())
    bad=[k for k,v in manifest.items() if digest(root/k)!=v]
    missing=[k for k in manifest if not (root/k).exists()]
    extra=[str(p.relative_to(root)) for p in root.rglob('*')
           if p.is_file() and p.name!='MANIFEST18.sha256.json'
           and str(p.relative_to(root)) not in manifest]
    return dict(files=len(manifest),mismatches=bad,missing=missing,extra=extra,
                ok=not bad and not missing and not extra)


if __name__=='__main__':
    if sys.argv[1]=='build':
        out=Path(sys.argv[2])
        m=build(out,sys.argv[3:])
        print('manifest files:',len(m))
    elif sys.argv[1]=='verify':
        print(json.dumps(verify(Path(sys.argv[2])),indent=1))
