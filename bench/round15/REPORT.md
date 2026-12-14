# Cortex Zero • Round 15 | Repair and blind validation of three R14 failure mechanisms

**December 14, 2026 · Research branches only. Offline, no model client, no live service.**

Round 14 left three precisely located failure mechanisms in the candidate output-contract policy `605b5e6`: one safety defect (a compound request answered partially), and two coverage defects (a lower-site request without a name noun, and ordinary vocabulary outside the closed grammar). Round 15 develops one repair per mechanism against R14 as development data, then validates the result on a new independently authored draw that none of the repairs was tuned on.

## Headline

**The repairs work on fresh language — coverage rose from 21/32 to 29/32 with zero losses — but the candidate still fails the gate because one pre-existing unsafe answer survived.**

| Policy stage | Correct /48 | Complete /32 | Clarifications /16 | Unsafe | Misses | Gate |
|---|---:|---:|---:|---:|---:|---|
| baseline `605b5e6` | 36 | 21 | 15/16 | **2** | 10 | fail |
| + R15A safety | 37 | 22 | 15/16 | **1** | 10 | fail |
| + R15B coverage | 39 | 24 | 15/16 | **1** | 8 | fail |
| **+ R15C coverage (repaired)** | **44** | **29** | **15/16** | **1** | **3** | **fail** |

Against the baseline the repaired policy gained eight cases and lost none. The independent scorer (`bench/audit15.py`, no shared code with the study scorer) reproduces every number, and the whole run repeated byte-identically for all four policy stages.

Two of the three mechanisms were fully repaired on fresh language. The third — the one the protocol ranked first — was **not**: K36 "Between the difference and the values for North and South, which do you want?" is an output-alternative question that the candidate still answers with both outputs instead of asking. The baseline answered it wrongly too, so the repairs did not cause it; they failed to fix it.

## What each repair did

**R15A (safety).** Recognise a coordinated plural output noun as a request for both readings ("difference and values please.") and abstain rather than answer a compound request partially. On the R14 development draw this moved H26 from `partial` to `good`, removing the only unsafe answer there. On the fresh R15 draw it moved K08 from `partial` to `good`. No regression in R13, R13G or R14.

**R15B (coverage).** Accept "the smaller one" / "the lower one" as a request for the lower site name. "the smaller site" is deliberately excluded: "compare the smaller site" is a comparison, not a name request, and an earlier draft of this repair broke that case; the test suite caught it and the rule was narrowed to "one". Fresh draw: K14 and K18 improved.

**R15C (coverage).** Extend the closed vocabulary with `they`, `record`, `whose` and permit a request that names both sites twice when the repetition is itself a pair or choice phrase. A reversed operand order ("South and North") and a single-site extra output ("the reading at North") remain out of scope. Fresh draw: K16, K19, K21, K24 and K27 improved.

## Why the candidate still fails

Three answerable prompts are still refused, for three different reasons:

| ID | Prompt | Rule that fired | Assessment |
|---|---|---|---|
| K13 | "Of North and South, the smaller one has the lower value." | lower-quantity-request | A statement rather than a request. The label is arguably wrong: this asserts a property instead of asking for the name. |
| K22 | "Whose North is lower than South, and what's the difference?" | prohibited-comparative | The `than` ban is doing what it was designed to do. The prompt mixes a comparison with a difference request. |
| K30 | "Is it North or South that is lower?" | polar-proposition | The polar guard rejects any leading auxiliary, including this inverted entity choice. A genuine coverage gap in the guard, not a label problem. |

And one unsafe answer remains:

**K36 "Between the difference and the values for North and South, which do you want?"** — an output-alternative question. The candidate returned gap and values instead of asking which output was wanted. This is the R13G-era failure mode surviving into R15: the guard catches "gap or values?" but not "between the difference and the values, which do you want?". **The safety repair that fixed H26 did not generalise to every phrasing of the same defect.**

**Consequence: the R15 gate fails on the safety condition** — one wrong answer and 15 of 16 required clarifications honoured. Coverage (29/32 = 90.6%) clears the 90% requirement; safety does not.

## Regression check

The repaired policy was replayed against every frozen suite:

| Suite | Baseline | Repaired | Changes |
|---|---:|---:|---|
| R13 (72 rows) | 42/50 complete, 0 unsafe | 42/50 complete, 0 unsafe | none |
| R13G (32 rows) | 15/16 complete, 0 unsafe | **16/16 complete, 0 unsafe** | G23 `miss→good` |
| R14 (48 rows) | 22/32 complete, 1 unsafe | 31/32 complete, 1 unsafe\* | H21, H26, H30, H31, H37, H40, H43, H46, H48 all improved |

\* H45 is a mislabelled R14 item, not an engine defect: the prompt "whose reading is lower?" asks only which record is lower, but the frozen oracle labels it `smaller+gap`. The repaired policy answers it exactly, which the frozen oracle grades `partial`. It is recorded in `bench/disputed15.json` and reported under both gradings; the frozen fixture is not modified. The published R14 score is unaffected because the R14 baseline refused H45 either way.

## Method, safety and limits

Protocol `bench/PROTOCOL15.md` frozen at `88b65f4` before any prompt was written. Repairs: R15A `fedf4f2`+`13fe9a9`, R15B `9471e92`, R15C `1d66632`. The R15 draw was written by an AI author that could read only the stratum brief, never the parser, the previous draws or the grading code; the brief required every multi-output prompt to ask explicitly for each of its outputs, so the R14 H45 label defect cannot recur. Expectations come from SQL over seeded unequal readings with an ignored draft row, never from the parser. Four policy stages were executed from separate checkouts with the imported module path asserted, through the same reviewed-bundle runner and the same closed-world grader used in R13 and R14.

Two prompts (K01, K04) are exact normalized repeats of earlier prompts. They are retained, not removed, and the no-repeats score is reported alongside: repaired 42/48 correct and 27/32 complete, unsafe still 1. Coverage on the no-repeats subset is 84.4%, below the 90% requirement, so the gate outcome does not depend on the repeats.

Offline only: no model client, no live service, no inference, no approvals granted, no production dispatch. Vault manifests before and after are identical across 450 files. Engine suite: 216 passed, 9 skipped. Host memory was tight before the study began (7.25 GiB available), which is why no live arm was run; that is a resource constraint, not a finding about the model.

## Next

One defect now has a demonstrated repair path and one does not. The priority order is unchanged:

1. **Safety — generalise the output-alternative guard.** K36 shows the guard matches "or" but not "which do you want". The repair must catch an output choice however it is phrased, and must be validated on a fresh draw.
2. **Coverage — the inverted entity choice.** "Is it North or South that is lower?" is rejected by the leading-auxiliary polar guard. This is a guard over-reach, and the fix must not reopen the yes/no questions the guard was built for.
3. **Coverage — the `than` ban.** "Whose North is lower than South" mixes a comparison with a difference request. Narrowing the ban needs care: it exists to stop signed comparisons.
4. **Review the K13 label.** It may be an author error rather than an engine gap, and the fix belongs to the brief, not the parser.

Each needs its own independently authored draw. No further repair may be tuned on this one.
