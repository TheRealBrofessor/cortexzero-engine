# Round 14 · Independent offline validation

[Report](REPORT.md) · [Corrections and sensitivity analysis](CORRECTION.md)

The candidate made 38 correct decisions in 48 cases, including 16 necessary clarifications. It completed 22 of 32 answerable requests. H26 returned only part of the answer. **The candidate failed the gate.**

## Reproduce from the ZIP

Use Bash, Python 3.12, coreutils and `cmp`. Run the following from the directory containing the ZIP and `SHA256SUMS`. No checkout, model, private data, network connection or package installation is needed for this bundle.

```bash
set -eu
sha256sum -c SHA256SUMS
work=$(mktemp -d "${TMPDIR:-$PWD}/r14.XXXXXXXX")
python3 -m zipfile -e round14-evidence.zip "$work"
cd "$work/round14/engine"
TMPDIR="$work" PYTHON=python3 bash bench/replay14.sh fixture "$work/out"
python3 bench/reasons14.py
```

The script runs three controllers in separate directories, checks the fresh rows against both historical runs and compares both scorecards with the archived files. Choose a **new** output directory for each run. A successful replay reproduces the failed policy gate. The separate diagnostic reads archived guard rows and explains the first rejection rule; it does not change grades.

`MANIFEST.sha256.json` covers all other files relative to `round14/`. `source14.json` and `AUTHOR_SPEC.md` capture the draw and brief. Inside `engine/`, `fixture/` holds the inputs, oracle, overlap check and hashes, `results/` and `results-repeat/` hold measured outcomes, and `regression/` is the separate Round 13 replay. `policies14/` contains the exact `complete13.py` blobs named by full commit. The shared modules are identical across the three revisions.

## Reproduce from the source branch instead

In a full clone of `research/round14-blind` containing the original (`c816249`), roles (`e340647`) and guard (`605b5e6`) revisions, run `bash bench/replay14.sh` at the repository root. It reads controller blobs with `git show` without creating or pruning worktrees. A shallow clone without those commits needs the standalone ZIP instead.
