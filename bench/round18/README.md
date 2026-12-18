# Round 18 evidence layout

- engine/ — Cortex Zero research worktree, branch `research/round18-semantic`
- source18d.json — the accepted 120-prompt validation draw, exactly as authored
- source18.json, source18b.json, source18c.json — the three draws the novelty gate rejected
- rejected/ — every rejected draw with its digest and reason
- fixture/ — frozen inputs, SQL-derived oracle, overlap audit, profile map and digests
- results/ — five-variant decision rows, study score, independent audit, failure attribution
- results-repeat/ — second run of all five variants, byte-identical to results/
- regression/ — R13, R13G, R14, R15, R16 and R17 replays under each variant
- gate_log/ — the novelty gate report for every attempt
- REPORT.md, BENCHMARK.md, ABLATION.md, FAILURES.md, REGRESSION.md, ARCHITECTURE.md, BASELINE.md, NOVELTY.md, RESOURCE_REPORT.md, INTEGRATION_PROPOSAL.md — the deliverables
- MANIFEST18.sha256.json — SHA-256 manifest of every archived file

**The gate ran before scoring.** Three draws were rejected before a fourth was
accepted, and no candidate was ever executed against a rejected draw.

Replay from the extracted archive root:

    bash engine/bench/replay18.sh engine/fixture out
    python3 engine/bench/archive18.py verify .

The replay script runs the study scorer and the independent audit scorer and
fails if they disagree. The archive is self-contained: the engine sources, the
bench harness, the frozen fixture and every result row are included.

**The R18 result is a failure.** The compositional semantic layer improves
coverage (9 to 26 of 74 answerable requests) and breaks safety (3 to 28 unsafe
answers). The mechanisms are documented in `FAILURES.md` and the frozen result
is preserved; no repair was made against this draw.
