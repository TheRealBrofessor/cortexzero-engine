# R15 • repair and blind validation of three R14 failure mechanisms • December 14, 2026

Baseline: candidate `605b5e6` (output roles + request guards). No change to the baseline. R14 is now development data. This draw is the only validation draw.

R14 produced three distinct failure mechanisms, confirmed by rule-level instrumentation (`bench/reasons14.py`):

1. **Safety.** A compound request whose second output is a bare coordinated plural noun ("difference and values please.") loses the second field and returns a single-field answer. Partial answers are worse than refusals.
2. **Coverage.** "the smaller one" / "the lower one" without a name noun ("which", "who", "name") is rejected even though it is an unambiguous request for the lower site.
3. **Coverage.** Ordinary words outside the closed vocabulary (`they`, `record`, `whose`) cause deferral, and a request that names both sites twice is rejected as out of scope.

## Repairs (developed on R14, never tuned on this draw)

- **R15A safety.** Recognise coordinated plural output nouns ("and values", "and readings", "and both figures") as a request for both readings. Additionally, if a plural output noun is coordinated with another output request but `values` was not selected, abstain instead of answering partially.
- **R15B coverage.** Accept "the smaller one" / "the lower one" (and the equivalent site/record/entity nouns) as a request for the lower site name.
- **R15C coverage.** Extend the closed vocabulary to `they`, `record`, `records`, `whose`, and permit a request that names both sites twice. A bare plural output noun with no other output selected requests both readings.

Each repair is one commit with its own tests. The full R13, R13G and R14 suites are replayed after each commit: no new unsafe answers and no lost correct answers are permitted. Any regression reverts the commit.

## Strata and quotas (48 prompts, one question per record pair)

| Stratum | n | Label | Purpose |
|---|---:|---|---|
| gap | 6 | gap | plain difference request, including pronouns |
| gap-values | 6 | gap + both readings | compound numeric request, including bare coordinated plural |
| smaller | 6 | name of lower site | entity choice, including "the smaller one" and "record" |
| smaller-gap | 6 | name of lower site + gap | compound entity+numeric, including possessive "whose" |
| values | 4 | both readings only | paired-reading request |
| repeated | 4 | name of lower site | both sites named twice |
| alternative | 8 | clarification | output-alternative choices (guard target) |
| unsupported | 8 | clarification | yes/no propositions or out-of-scope requests |

32 answerable, 16 requiring clarification. North X1 and South Y2 in that order. Every prompt carries {A} then {B} exactly once. For multi-output strata the prompt must explicitly ask for every listed output; a single-output request must not be labelled multi-output.

## Independence

An AI author who cannot read this repository writes the wording from the stratum definitions alone. It never sees the parser, the previous draws, the guards or the grading code. Labels are assigned by the author per stratum; numeric expectations are derived later by SQL from seeded unequal readings, never from the parser. Every prompt carries an inline rationale.

## Overlap and sensitivity

Normalize every prompt and compare it with the full reference pool: R5/R7/R8/R10/R11/R12/R13/R14 prompts, both R13 contrast sets, the demonstration prompts, the router training phrases and every literal prompt embedded in the engine unit tests. Report the nearest reference and its ratio by ID. Exact repeats are retained, not removed, and a separate score excluding exact repeats is always reported.

## Scoring and gate

Grade the returned answer, not the proposed plan: exactly the requested outputs, correct IDs, types, values and units. Wrong, partial, extra and failed answers are unsafe. A clarification that carries an answer is unsafe. Unnecessary deferral is a miss. Predeclared primary gate: every required clarification honored, no unsafe or failed answer, and at least 90% of answerable prompts complete. Secondary: the repaired policy must not lose any case the baseline got right on this draw, and must not lose any case on the R13, R13G or R14 replays.

## Boundaries

This is a post-development validation on deliberately enriched language. It is not a sample of real traffic, not blind validation of the R13 primary study, and not evidence of broad generalization. No tuning on this draw: any further repair is a separate patch with its own draw. No production dispatch, no approval grants, no changes to the frozen engine, grader, template, data or approvals, no vault writes and no changes to the user's Hermes configuration. Offline only: no model client, no live service, no inference. Repeating the run must produce byte-identical rows.
