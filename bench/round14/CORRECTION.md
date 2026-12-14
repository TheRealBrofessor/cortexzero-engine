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
