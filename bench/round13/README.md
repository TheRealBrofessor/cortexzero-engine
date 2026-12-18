# Round 13 · Whole-output selection and transfer

Start with [the study and dated correction](REPORT.md). The failed InferSSD warm-up contributed no scored primary requests. The separate diagnostic and the local R13G transfer study are not replacements for that run. The archived results do not authorize production use.

## Offline replay

From this directory, use Bash, Git, coreutils, cmp and Python 3.12 with a writable private scratch directory. Check the download before extracting it. No model, API endpoint or private data is required.

```bash
set -eu
sha256sum -c SHA256SUMS
work=$(mktemp -d "${TMPDIR:-$PWD}/r13.XXXXXXXX")
python3 -m zipfile -e round13-evidence.zip "$work"
cd "$work/round13"
TMPDIR="$work" PYTHON=python3 bash replay.sh
```

`MANIFEST.sha256.json` lists every member except itself, relative to `round13/`. `final.json` holds the primary scores; `diagnostic.json` holds the separate label-copy and semantic probe. `guard/results/score.json` contains results with and without overlaps. Replay rebuilds local decisions and checks recorded responses, not original timing or fresh inference. Do not enable optimized Python assertions.
