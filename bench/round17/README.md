# Round 17 evidence layout

- engine/ — Cortex Zero research worktree, branch research/round17-vocabulary
- source17c.json — the accepted draw (the third attempt)
- rejected/ — the two draws rejected by the novelty gate, with digests and reasons
- fixture/ — frozen inputs, SQL-derived oracle, overlap audit and digests
- results/ — four-stage policy decision rows, study score and independent audit
- results-repeat/ — second run of all four stages, byte-identical to results/
- regression/ — R16, R13G and R13 replays under the repaired policy
- REPORT.md — findings
- pre.json / post.json — vault integrity manifests (excluded from the archive)

Three views are always reported: the full draw, the no-exact-repeats subset and the **fresh-only** subset that also excludes prompts repeated from any suite used as development data for these repairs. The fresh subset is the primary blind evidence.

Replay from the extracted archive root:

    export PYTHONPATH=.
    bash engine/bench/replay17.sh engine/fixture out
    python3 engine/bench/audit17.py engine/fixture out baseline vocabulary inverted repaired
    python3 engine/bench/reasons17.py
    python3 engine/bench/reconcile17.py .

The archived policy stages are referenced by commit: baseline `659ba3b`, vocabulary `b909d01`, inverted `058a28d`, repaired `75c02e3`. Rebuild them with `git worktree add --detach <dir> <commit>` from the same repository; the runner asserts the imported module path so a wrong checkout cannot be scored silently.
