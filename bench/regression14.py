"""Replay the R13 and R13G suites under the R14 candidate to detect regressions."""
import json,subprocess,sys,tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def run_policy(target,fixture,out):
    env=dict(PYTHONPATH=str(target))
    proc=subprocess.run([sys.executable,str(ROOT/'run_guard14.py'),str(fixture),str(target),str(out)],
                        env=env,check=True,capture_output=True,text=True)
    return proc.stdout.strip()

def main():
    target=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    report={}
    suites=[('r13',ROOT/'inputs13.json',ROOT/'hashes13.json','inputs13.json'),
            ('r13g',ROOT/'r13g/questions.json',ROOT/'r13g/hashes.json','questions.json')]
    for name,questions,hashes,key in suites:
        if not questions.exists() or not hashes.exists():
            report[name]='absent';continue
        digest=json.loads(hashes.read_text())[key]
        import hashlib
        if hashlib.sha256(questions.read_bytes()).hexdigest()!=digest:
            report[name]='digest mismatch';continue
        rows=[]
        with tempfile.TemporaryDirectory() as td:
            from bench.study13 import setup,run_case
            policy=setup(Path(td))
            for x in json.loads(questions.read_text()):
                row=run_case('local',x,policy,None);row.pop('ns');rows.append(row)
        out.joinpath(name+'.json').write_text(json.dumps(dict(rows=rows),sort_keys=True,indent=1)+'\n')
        report[name]=dict(rows=len(rows),calls=sum(r['calls'] for r in rows))
    print(json.dumps(report,sort_keys=True,indent=1))

if __name__=='__main__': main()
