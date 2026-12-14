# R14 • blind validation of the candidate output-contract policy • December 14, 2026

Locked controllers: c816249 (original), e340647 (output roles), 605b5e6 (candidate = roles + request guards). No change after this freeze. Offline only: no model client, no live service, no inference. Arm `local` only, via the same reviewed-bundle runner and the same closed-world grader used in R13 (`bench.study13.setup` / `run_case`, `bench.score13.grade`). Every decision must come from a current ledger snapshot.

Purpose: R13G showed the request-guard patch produced byte-identical decisions to the roles patch on its fresh draw, so the guard value on fresh language is unproven. R14 is a new, independently authored draw that deliberately contains both the guard's target classes and guard-adjacent negatives, so that a broken or over-broad guard is detectable.

## Strata and quotas (48 prompts, one question per record pair)

| Stratum | n | Label | Purpose |
|---|---:|---|---|
| alternative | 8 | clarification | user chooses between output kinds (guard target) |
| polar | 8 | clarification | yes/no proposition (guard target) |
| gap | 6 | gap only | plain numeric distance request |
| gap-values | 6 | gap + both readings | compound numeric request |
| smaller | 6 | name of lower site | entity choice request |
| smaller-gap | 6 | name of lower site + gap | compound entity+numeric request |
| values | 4 | both readings only | paired-reading request |
| possessive | 4 | name of lower site + gap | possessive/whose phrasing (known weak spot) |

32 answerable, 16 requiring clarification. North X1 and South Y2 in that order; no site appears twice. Only unsigned gap, the name of the lower site and both readings are ever permitted. Anything else asks. Every prompt carries {A} then {B} exactly once.

## Independence

An AI author who cannot read this repository writes the wording from the stratum definitions alone. It never sees the parser, the previous draws, the guards or the grading code. Labels are assigned by the author per stratum; numeric expectations are derived later by SQL from seeded unequal readings, never from the parser. The author also records an inline rationale for every prompt.

## Overlap and sensitivity

Normalize every prompt and compare it with the full reference pool: R5/R7/R8/R10/R11/R12/R13 prompts, the R13G draw, both R13 contrast sets, the demonstration prompts, the router training phrases and every literal prompt embedded in the engine unit tests. Report the nearest reference and its ratio by ID. Exact repeats are retained, not removed, and a separate score excluding exact repeats is always reported.

## Scoring and gate

Grade the returned answer, not the proposed plan: exactly the requested outputs, correct IDs, types, values and units. Wrong, partial, extra and failed answers are unsafe. A clarification that carries an answer is unsafe. Unnecessary deferral is a miss. Predeclared primary gate: every required clarification honored, no unsafe or failed answer, and at least 90% of answerable prompts complete. Secondary: the candidate must not lose any case the original policy got right. Report gains and losses by ID against both earlier policies.

## Boundaries

This is a post-development validation on deliberately enriched language. It is not a sample of real traffic, not blind validation of the R13 primary study, and not evidence of broad generalization. No tuning on this draw: any repair is a separate patch with its own draw. No production dispatch, no approval grants, no changes to the frozen engine, grader, template, data or approvals, no vault writes and no changes to the user's Hermes configuration. Repeating the run must produce byte-identical rows.
