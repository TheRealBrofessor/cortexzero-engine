# Round 13 evidence archive

`REPORT.md` is the written study. `round13-evidence.zip` is the reproducible bundle
(whitelisted source subset, frozen fixtures, SQL oracle, raw rows, host telemetry,
failed-run evidence, diagnostic probe, scorer and replay scripts) with
`MANIFEST.sha256.json` listing every member digest.

Verify from a clean extraction:

```bash
python3 -m zipfile -t round13-evidence.zip
python3 -m zipfile -e round13-evidence.zip /tmp/r13
cd /tmp/r13/round13
TMPDIR=/tmp PYTHON=python3 bash replay.sh
```

The replay is offline. It does not start a model, download weights or touch private
data. The fresh transfer diagnostic is replayed by
`python3 guard/replay_guard.py /tmp/r13-guard`.

Branches: `research/round13-completeness` (frozen primary study),
`research/round13-output-roles` (development patch, not validated for release),
`research/round13-request-guards` (development patch and fresh transfer diagnostic).
