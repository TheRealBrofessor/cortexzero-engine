# Round 16 evidence layout

- engine/ — Cortex Zero research worktree, branch research/round16-generalise
- source16.json — the 48 authored prompts, exactly as written
- fixture/ — frozen inputs, SQL-derived oracle, overlap audit, provenance file and digests
- results/ — four-stage policy decision rows, study score and independent audit
- results-repeat/ — second run of all four stages, byte-identical to results/
- regression/ — R15, R14, R13G and R13 replays under the repaired policy
- REPORT.md — findings
- pre.json / post.json — vault integrity manifests (excluded from the archive)

Three views are always reported: the full draw, the no-exact-repeats subset and the **fresh-only** subset that also excludes prompts repeated from any suite used as development data for these repairs. The fresh subset is the primary blind evidence.

Replay from the extracted archive root:

    export PYTHONPATH=.
    bash engine/bench/replay16.sh engine/fixture out
    python3 engine/bench/audit16.py engine/fixture out baseline safety coverage repaired
    python3 engine/bench/provenance16.py

The archived policy stages are referenced by commit: baseline `1d66632`, safety `713077a`, coverage `31a4f8c`, repaired `659ba3b`. Rebuild them with `git worktree add --detach <dir> <commit>` from the same repository; the runner asserts the imported module path so a wrong checkout cannot be scored silently.
