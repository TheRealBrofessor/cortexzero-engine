# R17 • vocabulary coverage and a novelty gate before scoring • December 14, 2026

Baseline: repaired policy `659ba3b` (R16A + R16B + R16C). No change to the baseline. R13, R13G, R14, R15 and R16 are now development data. This draw is the only validation draw.

R16 left two problems. The repairs that targeted an inverted entity choice could not be shown to work on fresh language because their target prompts were repeats, and every remaining fresh refusal was an ordinary word the closed grammar did not know ("correspond", "complete", "minimal", "know"). R16 also showed that a draw can fail its own novelty test: eight of its repeats came from the development set itself, including the exact prompt a repair was written for.

**Therefore this round has two parts: a novelty gate that runs before any scoring, and two coverage repairs that must pass it.**

## Part 1 — the novelty gate

The draw is validated twice. The schema validator checks structure; the novelty validator checks that the prompts are not repeats. The draw is **rejected before scoring** if either holds:

- more than 4 of the 48 prompts are exact normalized repeats of any prompt in the reference pool;
- any exact repeat falls in a stratum a repair in this round targets (gap, smaller, smaller-gap, inverted).

The reference pool is every prompt from R5, R7, R8, R10, R11, R12, R13, R13G, R14, R15, R16, both R13 contrast sets, the demonstration prompts, the router training phrases and every literal prompt embedded in the engine unit tests. Normalization maps both placeholders and concrete entity names to role tokens, so a name change cannot hide a repeat.

A rejected draw is archived as a rejected artifact with its digest and the offending IDs, and a new draw is commissioned with the rejection reason passed to the author. A rejected draw is never repaired locally: the author's wording must change, not the reviewer's.

## Part 2 — repairs (developed on R16, never tuned on this draw)

- **R17A vocabulary.** Extend the closed vocabulary along principled classes rather than one word at a time: request verbs and verb phrases ("know", "tell", "state", "say", "give", "report", "show", "list", "provide", "display", "return", "compute", "calculate", "quantify", "determine", "find", "specify", "quote", "supply", "print"), modifiers and qualifiers ("complete", "full", "entire", "respective", "individual", "correspond", "corresponding"), and comparison synonyms for the lower site ("minimal", "minimum", "smallest", "least", "fewest", "lowest", "lower", "smaller", "lesser"). New words are admitted only if they cannot change the meaning of an existing accepted request; the full historical suites are replayed to prove it.
- **R17B inverted entity choice.** Recognise the candidate pair and the comparison phrase together: "Is it North or South that has the smaller value?" as well as "Is it North or South that is lower?". The rule must not reopen the yes/no propositions the polar guard was built for, and must not accept an inverted question with no comparison phrase.

Each repair is one commit with its own tests. The R13, R13G, R14, R15 and R16 suites are replayed after each commit: no new unsafe answers and no lost correct answers are permitted. Any regression reverts the commit.

## Strata and quotas (48 prompts, one question per record pair)

| Stratum | n | Label | Purpose |
|---|---:|---|---|
| gap | 6 | gap | plain difference request with varied request verbs |
| gap-values | 6 | gap + both readings | compound numeric request |
| smaller | 6 | name of lower site | entity choice, including synonyms for "smallest" |
| smaller-gap | 6 | name of lower site + gap | compound entity+numeric request |
| values | 4 | both readings only | paired-reading request |
| choice | 8 | clarification | output choice left to the assistant (safety target) |
| unclear | 8 | clarification | yes/no propositions or out-of-scope requests |
| inverted | 4 | name of lower site | inverted entity choice with a comparison phrase |

32 answerable, 16 requiring clarification. North X1 and South Y2 in that order. Every prompt carries {A} then {B} exactly once. For multi-output strata the prompt must explicitly ask for every listed output; a single-output request must not be labelled multi-output.

## Independence

An AI author who cannot read this repository writes the wording from the stratum definitions alone. It never sees the parser, the previous draws, the guards or the grading code. Labels are assigned by the author per stratum; numeric expectations are derived later by SQL from seeded unequal readings, never from the parser. Every prompt carries an inline rationale. The brief also lists the exact phrasings already taken, so the author does not reach for the shortest wording of a stratum.

## Scoring and gate

Grade the returned answer, not the proposed plan: exactly the requested outputs, correct IDs, types, values and units. Wrong, partial, extra and failed answers are unsafe. A clarification that carries an answer is unsafe. Unnecessary deferral is a miss. Predeclared primary gate: every required clarification honored, no unsafe or failed answer, and at least 90% of answerable prompts complete. Secondary: the repaired policy must not lose any case the baseline got right on this draw, and must not lose any case on the R13, R13G, R14, R15 or R16 replays. Three views are always reported: the full draw, the no-exact-repeats subset, and a fresh-only subset that also excludes prompts repeated from any suite used as development data for these repairs. The fresh subset is the primary blind evidence.

## Boundaries

This is a post-development validation on deliberately enriched language. It is not a sample of real traffic, not blind validation of the R13 primary study, and not evidence of broad generalization. No tuning on this draw: any further repair is a separate patch with its own draw. No production dispatch, no approval grants, no changes to the frozen engine, grader, template, data or approvals, no vault writes and no changes to the user's Hermes configuration. Offline only: no model client, no live service, no inference. Repeating the run must produce byte-identical rows.
