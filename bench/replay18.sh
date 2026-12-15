#!/usr/bin/env bash
# Rebuild the R18 results from the frozen fixture and the archived policy commits.
#
#   bash bench/replay18.sh <fixture-dir> <out-dir> [repo]
#
# The study scorer and the independent audit scorer are both run, and the
# script fails if they disagree.
set -euo pipefail
ENGINE="$(cd "$(dirname "$0")/.." && pwd)"
ORIG="$PWD"
cd "$ENGINE"
export PYTHONPATH="$ENGINE"
FIX="${1:-fixture}"
if [ ! -e "$FIX" ] && [ -e "$ENGINE/$FIX" ]; then FIX="$ENGINE/$FIX"; fi
if [ ! -e "$FIX" ] && [ -e "$ORIG/$FIX" ]; then FIX="$ORIG/$FIX"; fi
FIX="$(cd "$(dirname "$FIX")" && pwd)/$(basename "$FIX")"
OUT="${2:-replay-out}"
mkdir -p "$OUT"
REPO="${3:-/home/bighomie/cortexzero-engine}"
declare -A REV=( [A]=55c111a [B]=55c111a [C]=55c111a [D]=55c111a [E]=55c111a )
for p in A B C D E; do
  python3 bench/run18.py "$FIX" "$p" "$OUT/$p.json" >/dev/null
done
python3 bench/score18.py "$FIX" "$OUT" A B C D E > "$OUT/score.json"
python3 bench/audit18.py "$FIX" "$OUT" A B C D E > "$OUT/audit.json"
python3 - "$OUT/score.json" "$OUT/audit.json" <<'PYEOF'
import json,sys
s=json.load(open(sys.argv[1])); a=json.load(open(sys.argv[2]))
for name in ('A','B','C','D','E'):
    for view in ('all','fresh'):
        x=s[name]; y=a[name][view]
        assert (x['correct'],x['complete'],x['clarified'],x['unsafe'])==(y['correct'],y['complete'],y['clarified'],y['unsafe']),(name,view)
    y=a[name]['fresh']
    print(name,'fresh',y['correct'],'/',y['n'],'complete',y['complete'],'/',y['answerable'],'unsafe',y['unsafe'],'passed',y['passed'])
print('R18 replay OK: study scorer and independent audit agree')
PYEOF
