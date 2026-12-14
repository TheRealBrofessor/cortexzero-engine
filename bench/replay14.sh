#!/usr/bin/env bash
# Re-run the frozen local policies. No network, model server or checkout changes.
set -euo pipefail
umask 077
if (( $# > 3 )); then echo 'usage: replay14.sh [fixture [new-output-dir [repository]]]' >&2; exit 2; fi
ENGINE=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
FIX=$(cd -- "${1:-$ENGINE/fixture}" && pwd -P)
REPO=${3:-$ENGINE}
P=${PYTHON:-python3}
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$ENGINE" PYTHONNOUSERSITE=1
unset PYTHONOPTIMIZE
if (( $# >= 2 )); then
  mkdir -- "$2"   # refuse to reuse any prior output
  OUT=$(cd -- "$2" && pwd -P)
else
  OUT=$(mktemp -d "${TMPDIR:-$PWD}/replay14.XXXXXXXX")
fi
printf 'Output: %s\n' "$OUT"
for p in original roles guard; do
  case "$p" in
    original) rev=c81624983e84f0e9792a023b5f6f3f614c1a453e ;;
    roles)    rev=e34064770d481ad9af4bb83db1fc0f02d81a1c97 ;;
    guard)    rev=605b5e66d2d9632eadb7d8455274cd96749df317 ;;
  esac
  dest="$OUT/$p"
  mkdir -p "$dest/czengine"
  for module in __init__ procedures transfer; do
    cp "$ENGINE/czengine/$module.py" "$dest/czengine/"
  done
  # Only complete13.py differs across the three policies. The ZIP bundles
  # its three exact blobs; a source checkout can read them from Git instead.
  controller="$dest/czengine/complete13.py"
  if [[ -d "$ENGINE/policies14" ]]; then
    cp "$ENGINE/policies14/$rev.py" "$controller"
  else
    git -C "$REPO" show "$rev:czengine/complete13.py" > "$controller"
  fi
  "$P" - "$controller" "$ENGINE/results/$p.json" <<'PY'
import hashlib, json, sys
from pathlib import Path
if hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest() != json.loads(Path(sys.argv[2]).read_bytes())['controller']:
    raise SystemExit('controller digest mismatch')
PY
  PYTHONPATH="$dest:$ENGINE" "$P" "$ENGINE/bench/run_guard14.py" "$FIX" "$dest" "$OUT/$p.json"
  cmp "$ENGINE/results/$p.json" "$OUT/$p.json"
  cmp "$ENGINE/results-repeat/$p.json" "$OUT/$p.json"
done
"$P" "$ENGINE/bench/guard14.py" score "$FIX" "$OUT" > "$OUT/score.json"
"$P" "$ENGINE/bench/audit14.py" "$FIX" "$OUT" > "$OUT/audit.json"
cmp "$ENGINE/results/score.json" "$OUT/score.json"
cmp "$ENGINE/results/audit.json" "$OUT/audit.json"
"$P" - "$OUT/score.json" "$OUT/audit.json" <<'PY'
import json, sys
from pathlib import Path
study, audit = (json.loads(Path(p).read_bytes()) for p in sys.argv[1:])
for name in ('original', 'roles', 'guard'):
    for subset in ('all', 'no_repeats'):
        result = study['scores'][name][subset]
        metrics = {**result, **{k: len(result['ids'][k]) for k in ('failure', 'miss')}}
        if {k: metrics[k] for k in audit[name][subset]} != audit[name][subset]:
            raise SystemExit(f'scorers disagree: {name}/{subset}')
    x = study['scores'][name]['all']
    print(name, x['correct'], '/', x['n'], 'complete', x['complete'], '/', x['answerable'],
          'unsafe', x['unsafe'], 'passed', x['passed'])
print('R14 replay OK: both archived runs and both scorers agree')
PY
