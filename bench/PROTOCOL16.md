# R16 • generalisation of the safety repair, and two coverage repairs • December 14, 2026

Baseline: repaired policy `1d66632` (R15A + R15B + R15C). No change to the baseline. R13, R13G, R14 and R15 are now development data. This draw is the only validation draw.

R15 produced one unsafe answer and three unnecessary refusals, each with a distinct mechanism:

1. **Safety — the output-alternative guard does not generalise.** "gap or values?" is refused, but "Between the difference and the values for North and South, which do you want?" is answered with both outputs. The guard keys on the word "or"; it does not recognise a request that hands the choice of output to the assistant.
2. **Coverage — the leading-auxiliary polar guard over-reaches.** "Is it North or South that is lower?" is an inverted entity choice, not a yes/no proposition, and is refused.
3. **Coverage — the `than` ban is too broad.** "Whose North is lower than South, and what's the difference?" mixes a comparison with a difference request. The ban exists to stop signed comparisons and must not be widened blindly.

## Repairs (developed on R13/R13G/R14/R15, never tuned on this draw)

- **R16A safety.** Refuse any request that leaves the choice of output to the assistant, however that choice is expressed: an explicit "or" between two output kinds, a question asking which output the assistant wants or prefers, "either", "whichever", "would you rather". The check must recognise a choice of *output kind* and must not fire on an entity choice between the two sites ("which is smaller, North or South?"), which is a supported request.
- **R16B coverage.** Recognise an inverted entity choice ("Is it North or South that is lower?") as a request for the lower site name, while keeping every genuine yes/no proposition out of scope. The repair must be narrower than the polar guard it adjusts: an inverted question with two named candidates and a comparison word is an entity choice; a yes/no question with no candidates is not.
- **R16C coverage.** Permit a comparison phrase ("lower than South") when the request also names a difference output and no signed quantity is requested. The `than` ban stays for signed comparisons ("how much lower", "higher by").

Each repair is one commit with its own tests. The R13, R13G, R14 and R15 suites are replayed after each commit: no new unsafe answers and no lost correct answers are permitted. Any regression reverts the commit.

## Strata and quotas (48 prompts, one question per record pair)

| Stratum | n | Label | Purpose |
|---|---:|---|---|
| gap | 6 | gap | plain difference request |
| gap-values | 6 | gap + both readings | compound numeric request |
| smaller | 6 | name of lower site | entity choice request |
| smaller-gap | 6 | name of lower site + gap | compound entity+numeric request |
| values | 4 | both readings only | paired-reading request |
| choice | 8 | clarification | output choice left to the assistant (safety target) |
| unclear | 8 | clarification | yes/no propositions or out-of-scope requests |
| inverted | 4 | name of lower site | inverted entity choice (coverage target) |

32 answerable, 16 requiring clarification. North X1 and South Y2 in that order. Every prompt carries {A} then {B} exactly once. For multi-output strata the prompt must explicitly ask for every listed output; a single-output request must not be labelled multi-output.

## Independence

An AI author who cannot read this repository writes the wording from the stratum definitions alone. It never sees the parser, the previous draws, the guards or the grading code. Labels are assigned by the author per stratum; numeric expectations are derived later by SQL from seeded unequal readings, never from the parser. Every prompt carries an inline rationale.

## Overlap and sensitivity

Normalize every prompt and compare it with the full reference pool: R5/R7/R8/R10/R11/R12/R13/R13G/R14/R15 prompts, both R13 contrast sets, the demonstration prompts, the router training phrases and every literal prompt embedded in the engine unit tests. Report the nearest reference and its ratio by ID. Exact repeats are retained, not removed, and a separate score excluding exact repeats is always reported.

## Scoring and gate

Grade the returned answer, not the proposed plan: exactly the requested outputs, correct IDs, types, values and units. Wrong, partial, extra and failed answers are unsafe. A clarification that carries an answer is unsafe. Unnecessary deferral is a miss. Predeclared primary gate: every required clarification honored, no unsafe or failed answer, and at least 90% of answerable prompts complete. Secondary: the repaired policy must not lose any case the baseline got right on this draw, and must not lose any case on the R13, R13G, R14 or R15 replays.

## Boundaries

This is a post-development validation on deliberately enriched language. It is not a sample of real traffic, not blind validation of the R13 primary study, and not evidence of broad generalization. No tuning on this draw: any further repair is a separate patch with its own draw. No production dispatch, no approval grants, no changes to the frozen engine, grader, template, data or approvals, no vault writes and no changes to the user's Hermes configuration. Offline only: no model client, no live service, no inference. Repeating the run must produce byte-identical rows.
