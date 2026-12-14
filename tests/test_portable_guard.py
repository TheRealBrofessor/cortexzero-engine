"""A copied runner must use its sibling scorer, never a laboratory checkout."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def test_guard_portable(tmp_path):
    runner = tmp_path / 'run_guard_policy.py'
    shutil.copyfile(ROOT / 'bench' / runner.name, runner)
    args = [sys.executable, str(runner), str(ROOT/'bench/r13g'), str(ROOT), str(tmp_path/'out.json')]
    env = dict(os.environ, PYTHONPATH=str(ROOT), PYTHONDONTWRITEBYTECODE='1')
    missing = subprocess.run(args, env=env, cwd=tmp_path, capture_output=True, timeout=30)
    assert missing.returncode != 0
    assert os.fsencode(tmp_path/'guard_trial.py') in missing.stderr
    shutil.copyfile(ROOT/'bench/guard_trial.py', tmp_path/'guard_trial.py')
    subprocess.run(args, env=env, cwd=tmp_path, check=True, timeout=30)
    assert (tmp_path/'out.json').read_bytes() == (ROOT/'bench/r13g/guard.json').read_bytes()
