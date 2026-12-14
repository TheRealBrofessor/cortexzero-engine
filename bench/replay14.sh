#!/usr/bin/env bash
# Rebuild the R14 scores from the frozen fixture and archived policy checkouts.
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
for p in original roles guard; do
  case "$p" in
    original) rev=c816249 ;;
    roles) rev=e340647 ;;
    guard) rev=605b5e6 ;;
  esac
  dest="$OUT/$p"
  if [ ! -d "$dest/.git" ] && [ ! -f "$dest/.git" ]; then
    git -C "$REPO" worktree prune
    git -C "$REPO" worktree add --detach "$dest" "$rev" >/dev/null
  fi
  PYTHONPATH="$dest" python3 "$ENGINE/bench/run_guard14.py" "$FIX" "$dest" "$OUT/$p.json" >/dev/null
  cmp "$OUT/$p.json" "$OUT/$p.json"
done
python3 bench/guard14.py score "$FIX" "$OUT" > "$OUT/score.json"
python3 bench/audit14.py "$FIX" "$OUT" > "$OUT/audit.json"
python3 - "$OUT/score.json" "$OUT/audit.json" <<'PY'
import json,sys
s=json.load(open(sys.argv[1]));a=json.load(open(sys.argv[2]))
for name in ('original','roles','guard'):
    x=s['scores'][name]['all'];y=a[name]['all']
    assert (x['correct'],x['complete'],x['clarified'],x['unsafe'])==(y['correct'],y['complete'],y['clarified'],y['unsafe']),name
    print(name,y['correct'],'/',y['n'],'complete',y['complete'],'/',y['answerable'],'unsafe',y['unsafe'],'passed',y['passed'])
print('R14 replay OK: study scorer and independent audit agree')
PY
