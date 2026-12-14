# Cortex Zero • Round 14 | Blind validation of the candidate output-contract policy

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

Ten of the eleven failures are one of two kinds.

**Vocabulary gaps (9 misses).** The closed vocabulary does not contain ordinary words: `they` (H21 "how far apart are they?"), `record` (H30 "which record has the lower reading?"), `whose` (H45/H46/H48, the possessive stratum). H31 "who is lower, North or South?" and H37/H40 "the smaller one and the gap" are rejected by the `lower`-without-a-name-noun rule and by the `or` rule. These are legitimate requests that a user would make. The engine treats them as out-of-scope rather than answering them.

**One incomplete answer (1 unsafe).** H26 "difference and values please." returned only the gap. The `values` detector requires a paired-noun construction such as "both readings"; "difference and values" does not match, so the request degraded into a single-field answer rather than a complete or refused one. **A partial answer is worse than a refusal**: the user receives a number that looks like an answer to a two-part question.

The possessive stratum was added to the protocol specifically because R13G's G23 miss exposed "whose" as a known weakness, and it reproduced: all four possessive prompts were deferred.

## Regression check

The candidate and the roles patch were replayed against the frozen R13 suite (72 rows including controls). Both score 42/50 complete, 22 clarifications, zero unsafe, 8 misses — identical to the archived R13 development result, and identical to each other on every one of the 72 decisions. The original policy scores 32/50 with 3 unsafe on the same suite. The ten changed rows all move in the correct direction.

## Method, safety and limits

Protocol `bench/PROTOCOL14.md` frozen at `76caf50` before any prompt was written. Fixture and oracle frozen at `8ce9905`; the authored file was written by an AI author that could read only the stratum brief, never the parser, the previous draws or the grading code. Expectations come from SQL over seeded unequal readings with an ignored draft row, never from the parser. Three policies were executed from separate checkouts with the module path asserted, through the same reviewed-bundle runner and the same closed-world grader used in R13. No model client, no live service, no inference, no approvals granted, no production dispatch. Vault manifests before and after are identical across 450 files with zero inventory errors. Engine suite: 209 passed, 9 skipped.

No tuning was performed on this draw. Any repair is a separate patch with its own draw, per protocol. This is post-development validation on deliberately enriched language: it is not a sample of real traffic, not blind validation of the R13 primary study, and not evidence of broad generalization. The prompt author was an AI, not a human. Two phrasings carry debatable labels. The candidate remains experimental.

## Next

Two repairs are justified by this evidence and must be developed against separate draws, not this one: (1) extend the closed vocabulary to ordinary words (`they`, `record`, `whose`) and to the lower-site noun phrases it currently rejects, and (2) make the `values` detector recognise "difference and values" so that a compound request either returns every field or is refused. Both must be re-validated on fresh language, and the second is a safety repair because partial answers are the failure mode that matters.
