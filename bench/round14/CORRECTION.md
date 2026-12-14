# Round 14 correction note · December 14, 2026

The Round 14 report and the live site section stated that all nine answerable refusals were **vocabulary gaps** in the closed grammar. Instrumenting the reject path rule by rule (`bench/reasons14.py`) shows that is true for five of them and wrong for four. The scores are unchanged; the failure attribution was incomplete and is corrected here. The original report text is preserved unchanged above; this note supersedes its attribution paragraph.

## Corrected mechanism split for the nine misses

| Mechanism | Count | IDs | Prompts |
|---|---:|---|---|
| Unknown vocabulary (`they`, `record`, `whose`) | 5 | H21, H30, H45, H46, H48 | "how far apart are they?", "which record has the lower reading?", the three "whose…" possessives |
| Repeated site mention | 2 | H31, H43 | "who is lower, North or South?", "North and South readings." |
| Lower-site request without a name noun | 2 | H37, H40 | "the smaller one and the gap.", "the lower one and the difference?" |

The repeated-site cases are a property of the draw as authored: every prompt was written as `{A} and {B}: …`, and in these two the author also spelled the names again inside the prompt, so after substitution each site appears twice and the engine's "each site exactly once" rule rejects the request. The prompt is redundant rather than unanswerable, and a user could reasonably write it. The other two are a deliberate grammar rule: a lower-site request must name the entity ("which", "who", "name", …) or use the "the lower site" construction.

## Sensitivity

If the two repeated-mention cases are treated as a fixture artifact of the author's prompt template rather than a coverage gap, coverage becomes 24/32 (75.0%) instead of 22/32 (68.75%). Both are below the predeclared 90% requirement, so **the gate outcome does not change**: the candidate fails, the one unsafe partial (H26) remains, and the guard patch's demonstrated benefit is unaffected.

## What this changes for the repair

The published "next" section proposed a single vocabulary extension. The evidence supports three separate repairs, in priority order:

1. **Safety (unchanged, still first):** the `values` detector must recognise "difference and values" so a compound request returns every field or is refused. H26 is the only unsafe answer.
2. **Coverage — name-noun requirement:** accept "the smaller one" / "the lower one" as a request for the lower site name (H37, H40).
3. **Coverage — vocabulary and repeated mention:** extend the closed vocabulary (`they`, `record`, `whose`) and decide explicitly whether a request that names both sites twice should be answered (H21, H30, H31, H43, H45, H46, H48).

No repair may be tuned on this draw; each still needs its own independently authored draw.

## Evidence

`bench/reasons14.py` replays the exact guard order from `czengine.complete13.decompose` and reports the first rule that rejects each prompt. It runs against the archived rows and reproduces the split above exactly. It is a post-hoc diagnostic added after the study was scored; it does not alter any score, and no scored artifact was modified.

## Publication correction · December 14, 2026 — counts and protocol deviations

The frozen candidate has **10 incorrect decisions**, not 11: nine unnecessary deferrals and one partial answer (H26). The possessive stratum was **1/4 correct**, not 0/4. H45, H46 and H48 used “whose” and were deferred. H47 used “who” and was answered completely. The frozen grouping is retained. Check `engine/results/score.json` → `scores.guard` and `engine/fixture/questions.json` in the ZIP.

The protocol said each site should appear once. H31 and H43 repeat both site names after placeholder substitution. Both remain misses in the primary result. **Excluding** those two cases gives 22/30 complete (73.3%); 24/32 (75%) would instead **assume both were solved**, a hypothetical upper bound for fixing those two misses only. Neither changes the decision: the frozen result is 22/32 complete (68.75%), below the 90% requirement, and H26 still fails the zero-unsafe requirement. The five vocabulary, two repeated-name and two missing-name-noun attributions stand. No labels or measured outcomes were edited.

The old download was a gzip-compressed tar file with a ZIP extension. This edition is a real ZIP with its own controller snapshots and no dependence on the study host. It checks the current output against both archived runs, rather than comparing a file with itself. Replay success means the evidence agrees, **not** that the policy passed the gate.
