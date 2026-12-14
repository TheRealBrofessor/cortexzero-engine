# Round 15 evidence layout

- engine/ — Cortex Zero research worktree, branch research/round15-repair
- source15.json — the 48 authored prompts, exactly as written
- fixture/ — frozen inputs, SQL-derived oracle, overlap audit and digests
- results/ — four-stage policy decision rows, study score and independent audit
- results-repeat/ — second run of all four stages, byte-identical to results/
- regression/ — R13, R13G and R14 replays under the repaired policy
- REPORT.md — findings
- pre.json / post.json — vault integrity manifests (excluded from the archive)

Replay from the extracted archive root:

    export PYTHONPATH=.
    bash engine/bench/replay15.sh engine/fixture out
    python3 engine/bench/audit15.py engine/fixture out baseline safety coverage repaired
    python3 engine/bench/reasons15.py        # post-hoc reject-reason attribution

The archived policy stages are referenced by commit: baseline `605b5e6`, safety `13fe9a9`, coverage `9471e92`, repaired `1d66632`. Rebuild them with `git worktree add --detach <dir> <commit>` from the same repository; the runner asserts the imported module path so a wrong checkout cannot be scored silently.
