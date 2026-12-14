# Round 14 evidence layout

- engine/ — Cortex Zero research worktree, branch research/round14-blind
- AUTHOR_SPEC.md — the stratum brief given to the independent author (no code, no parser, no prior draws)
- source14.json — the 48 authored prompts, exactly as written
- fixture/ — frozen inputs, SQL-derived oracle, overlap audit and digests
- results/ — per-policy decision rows, study score and independent audit
- results-repeat/ — second run of all three policies, byte-identical to results/
- regression/ — R13 suite replay under each policy
- REPORT.md — findings
- CORRECTION.md — dated correction to the failure attribution (scores unchanged)
- pre.json / post.json — vault integrity manifests (excluded from the archive)

Replay from the extracted archive root:

    export PYTHONPATH=.
    bash engine/bench/replay14.sh engine/fixture out
    python3 engine/bench/audit14.py engine/fixture out
    python3 engine/bench/reasons14.py        # post-hoc reject-reason attribution

The archived policies are referenced by commit: original `c816249`, output roles `e340647`, candidate `605b5e6`. Rebuild them with `git worktree add --detach <dir> <commit>` from the same repository; the runner asserts the imported module path so a wrong checkout cannot be scored silently.
