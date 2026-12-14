# Cortex Zero • Round 14 | Blind validation of the candidate output-contract policy

> **Reader note:** The [dated publication correction](#publication-correction) below supersedes conflicting statements in the preserved study text. Scores are unchanged.

**December 14, 2026 · Research branches only. Offline, no model client, no live service.**

The Round 13 candidate (output-roles patch `e340647` plus request-guards patch `605b5e6`) had never been validated on fresh language. R13G was a transfer diagnostic on deliberately failure-enriched prompts, and its guard patch produced byte-identical decisions to the roles patch, so the guard's value was **unproven**. R14 is a new independently authored draw, predeclared before authoring, scored once.

## Headline

**The candidate failed the predeclared gate, and the guard patch finally proved its worth on fresh language.**

- Guard removed every wrong answer that the roles patch produced on this draw (3 → 0), with no losses.
- The candidate completed 22/32 answerable prompts (68.8%) against a 90% requirement, and returned one unsafe partial.
- Original policy: 29/48 correct, 8 unsafe. Roles: 35/48, 4 unsafe. Candidate: 38/48, 1 unsafe.
- Nine answerable prompts were deferred that should have been answered, and one compound request was answered incompletely.

| Policy | Correct /48 | Complete /32 | Clarifications /16 | Unsafe | Misses | Gate |
|---|---:|---:|---:|---:|---:|---|
| original `c816249` | 29 | 17 | 12/16 | **8** | 11 | fail |
| output roles `e340647` | 35 | 22 | 13/16 | **4** | 9 | fail |
| **candidate `605b5e6`** | **38** | **22** | **16/16** | **1** | 9 | **fail** |

Zero exact normalized overlap with 227+ reference prompts, so the no-repeats score equals the full score. The independent scorer (`bench/audit14.py`, no shared code with the study scorer) reproduces every number. Repeating the run produced byte-identical rows for all three policies.

## What the guard actually bought

The guard patch targets output alternatives ("gap or values?") and polar propositions ("is the gap zero?"). On this draw it resolved three cases the roles patch answered wrongly — H04 "gap or values?", H06 "values or gap?" and H08 "tell me the gap or the smaller one or the values?" — turning them into correct clarifications. It lost nothing. The roles patch had already fixed the operand-versus-request confusion that made the original policy return unrequested readings.

**The guard's value is now demonstrated on fresh language.** It is not demonstrated to be sufficient: the candidate still fails on coverage.

## Why the candidate still fails

Ten of the eleven failures split into two kinds: nine unnecessary deferrals and one incomplete answer.

**Vocabulary gaps (5 of the 9 misses).** The closed vocabulary does not contain ordinary words: `they` (H21 "how far apart are they?"), `record` (H30 "which record has the lower reading?"), `whose` (H45/H46/H48, the possessive stratum). These are legitimate requests that a user would make. The engine treats them as out-of-scope rather than answering them.

> **Correction (December 14, 2026).** The first version of this paragraph attributed all nine refusals to vocabulary. Instrumenting the reject path rule by rule (`bench/reasons14.py`) shows the true split is five vocabulary gaps (H21, H30, H45, H46, H48), two refusals of a request that names both sites twice (H31, H43 — the author's prompt template wrote `{A} and {B}: …` and also spelled the names again inside), and two refusals of a lower-site request that omits a name noun (H37, H40 "the smaller one and the gap"). Scores are unchanged. Treating the two repeated-mention cases as a fixture artifact raises coverage from 22/32 to 24/32, still below the 90% requirement, so the gate outcome does not change. See `CORRECTION.md`.

**One incomplete answer (1 unsafe).** H26 "difference and values please." returned only the gap. The `values` detector requires a paired-noun construction such as "both readings"; "difference and values" does not match, so the request degraded into a single-field answer rather than a complete or refused one. **A partial answer is worse than a refusal**: the user receives a number that looks like an answer to a two-part question.

The possessive stratum was added to the protocol specifically because R13G's G23 miss exposed "whose" as a known weakness, and it reproduced: all four possessive prompts were deferred.

## Regression check

The candidate and the roles patch were replayed against the frozen R13 suite (72 rows including controls). Both score 42/50 complete, 22 clarifications, zero unsafe, 8 misses — identical to the archived R13 development result, and identical to each other on every one of the 72 decisions. The original policy scores 32/50 with 3 unsafe on the same suite. The ten changed rows all move in the correct direction.

## Method, safety and limits

Protocol `bench/PROTOCOL14.md` frozen at `76caf50` before any prompt was written. Fixture and oracle frozen at `8ce9905`; the authored file was written by an AI author that could read only the stratum brief, never the parser, the previous draws or the grading code. Expectations come from SQL over seeded unequal readings with an ignored draft row, never from the parser. Three policies were executed from separate checkouts with the module path asserted, through the same reviewed-bundle runner and the same closed-world grader used in R13. No model client, no live service, no inference, no approvals granted, no production dispatch. Vault manifests before and after are identical across 450 files with zero inventory errors. Engine suite: 209 passed, 9 skipped.

No tuning was performed on this draw. Any repair is a separate patch with its own draw, per protocol. This is post-development validation on deliberately enriched language: it is not a sample of real traffic, not blind validation of the R13 primary study, and not evidence of broad generalization. The prompt author was an AI, not a human. Two phrasings carry debatable labels. The candidate remains experimental.

## Next

Three repairs are justified by this evidence and must be developed against separate draws, not this one, in this priority order: (1) **safety** — make the `values` detector recognise "difference and values" so that a compound request either returns every field or is refused; partial answers are the failure mode that matters. (2) **coverage** — accept "the smaller one" / "the lower one" as a request for the lower site name (H37, H40). (3) **coverage** — extend the closed vocabulary (`they`, `record`, `whose`) and decide explicitly whether a request that names both sites twice should be answered (H21, H30, H31, H43, H45, H46, H48). All must be re-validated on fresh language.

<a id="publication-correction"></a>

## Publication correction · December 14, 2026 — counts and protocol deviations

The frozen candidate has **10 incorrect decisions**, not 11: nine unnecessary deferrals and one partial answer (H26). The possessive stratum was **1/4 correct**, not 0/4. H45, H46 and H48 used “whose” and were deferred. H47 used “who” and was answered completely. The frozen grouping is retained. Check `engine/results/score.json` → `scores.guard` and `engine/fixture/questions.json` in the ZIP.

The protocol said each site should appear once. H31 and H43 repeat both site names after placeholder substitution. Both remain misses in the primary result. **Excluding** those two cases gives 22/30 complete (73.3%); 24/32 (75%) would instead **assume both were solved**, a hypothetical upper bound for fixing those two misses only. Neither changes the decision: the frozen result is 22/32 complete (68.75%), below the 90% requirement, and H26 still fails the zero-unsafe requirement. The five vocabulary, two repeated-name and two missing-name-noun attributions stand. No labels or measured outcomes were edited.

The old download was a gzip-compressed tar file with a ZIP extension. This edition is a real ZIP with its own controller snapshots and no dependence on the study host. It checks the current output against both archived runs, rather than comparing a file with itself. Replay success means the evidence agrees, **not** that the policy passed the gate.
