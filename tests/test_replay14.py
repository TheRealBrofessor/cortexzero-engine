"""Integration tests for the offline Round 14 replay."""
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def test_replay_from_another_directory(tmp_path):
    # Avoid touching the caller's checkout or using its worktrees.
    script = ROOT / 'bench/replay14.sh'
    assert 'worktree prune' not in script.read_text()
    env = dict(os.environ, PYTHON=sys.executable, PYTHONDONTWRITEBYTECODE='1')
    output = tmp_path / 'new replay'
    cmd = ['bash', str(script), str(ROOT / 'fixture'), output.name]
    result = subprocess.run(cmd, cwd=tmp_path, env=env, capture_output=True, text=True, timeout=90)
    assert result.returncode == 0, result.stderr
    for name in ('original', 'roles', 'guard', 'score', 'audit'):
        assert (output/f'{name}.json').read_bytes() == (ROOT/'results'/f'{name}.json').read_bytes()
    assert subprocess.run(cmd, cwd=tmp_path, env=env, timeout=15).returncode != 0
