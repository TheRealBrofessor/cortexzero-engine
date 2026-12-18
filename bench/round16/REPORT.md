# Cortex Zero • Round 16 | Generalising the safety repair, and a draw that failed its own novelty test

**December 14, 2026 · Research branches only. Offline, no model client, no live service.**

Round 15 left one unsafe answer and three unnecessary refusals. Round 16 wrote three repairs against R15 as development data, then tested them on a new draw — and the draw itself failed the novelty check. Ten of the 48 prompts are exact normalized repeats of earlier prompts, and eight of those come from R15, the very set the repairs were developed against. One of them (M45) is the exact prompt the R16B repair was written for.

**This is the most important finding in the round, and it is a finding about the method, not the parser.**

## Headline

| Stage | View | Correct | Complete | Clarifications | Unsafe | Gate |
|---|---|---:|---:|---:|---:|---|
| baseline `1d66632` | fresh (38) | 32 | 20/25 | 12/13 | **1** | fail |
| + R16A safety | fresh (38) | 33 | 20/25 | 13/13 | **0** | fail |
| + R16B coverage | fresh (38) | 33 | 20/25 | 13/13 | **0** | fail |
| **+ R16C coverage (repaired)** | fresh (38) | **33** | **20/25** | **13/13** | **0** | fail |
| repaired | all (48) | 43 | 27/32 | 16/16 | **0** | fail |

**The safety repair generalises. The coverage repairs cannot be shown to.**

## The draw's novelty failure

Ten prompts are exact normalized repeats: M01, M02, M03, M13, M16, M37, M38, M44, M45, M46. Tracing provenance (`bench/provenance16.py`) shows M01–M03, M37, M38, M45 and M46 came from R15 and R13G or R10 — the development data for these repairs. M45 "Is it North or South that is lower?" is byte-for-byte the prompt R16B was built from; M46 "Which is lower, North or South?" is its R15 twin.

The protocol requires the full draw, a no-exact-repeats subset and a fresh-only subset. The fresh-only subset (38 prompts) is the primary blind evidence, and it is reported first everywhere in this report.

**Consequence: on genuinely fresh language, R16B and R16C gained nothing.** The inverted-stratum prompts M45 and M46 are repeats, so the R16B improvement visible in the all-views score is not blind evidence. M47 "Is it North or South that has the smaller value?" — genuinely fresh, and the only inverted prompt that is — is still refused, because the repair matches the pair form "North or South" but not "North or South that has the smaller value" after the auxiliary. **R16B's fresh-language benefit is unproven, not disproven.**

The reason the draw failed is worth recording: the author was asked for a "choice" stratum and naturally reached for the shortest way to express an output choice ("gap or values?"), which is exactly the wording the R13G-era prompts already used. Prompt-level novelty has to be checked, not assumed.

## What the safety repair achieved

R16A refuses a request that leaves the choice of output to the assistant, whatever wording carries it — "which do you want?", "would you rather", "do you want…", "whichever you prefer", "you choose", "you pick", "either".

On the full draw it converted M32 "Between gap and smaller, you pick for North and South." from a **wrong answer** to a correct clarification. On the fresh subset that is the only change, and it is the difference between one unsafe answer and zero. An entity choice between the two sites ("which is smaller, North or South?") is untouched — the check is narrower than the existing "or" rule and does not catch it.

## Remaining failures on fresh language

Five answerable prompts are still refused, for four distinct reasons:

| ID | Prompt | Reason | Assessment |
|---|---|---|---|
| M11 | "What is the difference between North and South, and which values correspond to each?" | unknown vocabulary ("correspond") | a real gap: a coordination word |
| M12 | "I need the gap between North and South and their complete readings." | unknown vocabulary ("complete") | a real gap: an adjective |
| M17 | "Which one is minimal, North or South?" | unknown vocabulary ("minimal") | a real gap: a synonym for "smallest" |
| M22 | "I need to know which is lower between North and South and the gap." | unknown vocabulary ("know") | a real gap: a verb |
| M47 | "Is it North or South that has the smaller value?" | R16B pattern too narrow | the inverted repair does not generalise |

Every remaining fresh miss is now a **vocabulary gap or an over-narrow pattern**, not a safety failure. That is a different and more tractable problem than the one Round 15 faced. The M11–M22 misses also show a structural weakness: the closed vocabulary admits "want", "need" and "give" but not "know", "complete" or "correspond", so ordinary request verbs and modifiers are refused.

The five misses are also what the coverage requirement turns on: 20/25 complete on the fresh subset is 80%, against the 90% requirement. **The repaired policy still fails the gate on coverage, having fixed safety.**

## Regression check

The repaired policy was replayed against every frozen suite:

| Suite | Baseline | Repaired | Changes |
|---|---:|---:|---|
| R13 (72 rows) | 42/50 complete, 0 unsafe | 42/50 complete, 0 unsafe | none |
| R13G (32 rows) | 16/16 complete, 0 unsafe | 16/16 complete, 0 unsafe | none |
| R14 (48 rows) | 31/32 complete, 1 unsafe\* | 31/32 complete, 1 unsafe\* | none |
| R15 (48 rows) | 30/32 complete, 0 unsafe | **31/32 complete, 0 unsafe** | K22, K30 improved; K36 `wrong→clarified` |

\* H45 is the mislabelled R14 item recorded in the Round 15 correction note, not an engine defect.

The R15 suite now **passes** its gate for the first time: 31/32 complete, all 16 clarifications honoured, zero unsafe. The R14 figure is unchanged because the repaired policy answers the mislabelled H45 exactly, which the frozen oracle grades `partial`.

## Method, safety and limits

Protocol `bench/PROTOCOL16.md` frozen at `07b9189` before any prompt was written. Repairs: R16A `713077a`, R16B `31a4f8c`, R16C `659ba3b`. The R16 draw was written by an AI author that could read only the stratum brief, never the parser, the previous draws or the grading code. Expectations come from SQL over seeded unequal readings with an ignored draft row, never from the parser. Four policy stages were executed from separate checkouts with the imported module path asserted, through the same reviewed-bundle runner and the same closed-world grader used in R13, R14 and R15.

The independent scorer (`bench/audit16.py`, no shared code with the study scorer) reproduces every number, and the whole run repeated byte-identically for all four stages.

Offline only: no model client, no live service, no inference, no approvals granted, no production dispatch. Vault manifests before and after are identical across 450 files. Engine suite: 223 passed, 9 skipped. Host memory was 6.08 GiB available before the study, which is why no live arm was run; that is a resource constraint, not a finding about the model.

## Next

1. **Coverage — the closed vocabulary.** M11, M12, M17 and M22 are all ordinary words the grammar does not know. The honest fix is a principled extension of request verbs, modifiers and comparison synonyms, validated on a fresh draw.
2. **Coverage — the inverted entity choice.** R16B must match the candidate pair and the comparison phrase together ("Is it North or South that has the smaller value?"), not just the pair.
3. **Method — a novelty gate on the draw, before scoring.** The protocol already required overlap reporting; the failure was that the repeats clustered in the very strata the repairs targeted. A draw should be rejected before it is scored when its exact repeats concentrate in the strata under test, and the author should be told that the shortest phrasing of a stratum is likely already taken.
4. **Review M17's label.** "Which one is minimal, North or South?" is a request for the name, and "minimal" is a legitimate synonym for "smallest"; but the vocabulary fix must be general, not an addition of this one word.

Each needs its own independently authored draw, with a novelty gate applied before scoring.
