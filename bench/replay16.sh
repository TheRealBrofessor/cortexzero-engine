#!/usr/bin/env bash
# Rebuild the R16 scores from the frozen fixture and archived policy checkouts.
set -euo pipefail
ORIG="$PWD"
FIX="${1:-fixture}"
if [ ! -e "$FIX" ] && [ -e "$ORIG/$FIX" ]; then FIX="$ORIG/$FIX"; fi
FIX="$(cd "$(dirname "$FIX")" && pwd)/$(basename "$FIX")"
ENGINE="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ENGINE"
export PYTHONPATH="$ENGINE"
OUT="${2:-replay-out}"
mkdir -p "$OUT"
REPO="${3:-/home/bighomie/cortexzero-engine}"
declare -A REV=( [baseline]=1d66632 [safety]=713077a [coverage]=31a4f8c [repaired]=659ba3b )
for p in baseline safety coverage repaired; do
  dest="$OUT/$p"
  if [ ! -e "$dest/.git" ] && [ ! -f "$dest/.git" ]; then
    git -C "$REPO" worktree prune
    git -C "$REPO" worktree add --detach "$dest" "${REV[$p]}" >/dev/null
  fi
  PYTHONPATH="$dest" python3 "$ENGINE/bench/run_guard16.py" "$FIX" "$dest" "$OUT/$p.json" >/dev/null
done
python3 bench/guard16.py score "$FIX" "$OUT" baseline safety coverage repaired > "$OUT/score.json"
python3 bench/audit16.py "$FIX" "$OUT" baseline safety coverage repaired > "$OUT/audit.json"
python3 - "$OUT/score.json" "$OUT/audit.json" <<'PY'
import json,sys
s=json.load(open(sys.argv[1]));a=json.load(open(sys.argv[2]))
for name in ('baseline','safety','coverage','repaired'):
    for view in ('all','no_repeats','fresh'):
        x=s['scores'][name][view];y=a[name][view]
        assert (x['correct'],x['complete'],x['clarified'],x['unsafe'])==(y['correct'],y['complete'],y['clarified'],y['unsafe']),(name,view)
    y=a[name]['fresh']
    print(name,'fresh',y['correct'],'/',y['n'],'complete',y['complete'],'/',y['answerable'],'unsafe',y['unsafe'],'passed',y['passed'])
print('R16 replay OK: study scorer and independent audit agree')
PY
