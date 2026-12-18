# Cortex Zero • Round 17 | The novelty gate worked, and it showed how narrow the grammar really is

**December 14, 2026 · Research branches only. Offline, no model client, no live service.**

Round 16 proved two things at once: the safety repair generalised on fresh language, and the draw itself failed its own novelty test because eight prompts were repeats of the development set. Round 17 did three things: it applied a **novelty gate before scoring**, it wrote two coverage repairs, and it commissioned a draw that had to survive the gate. The gate rejected two draws before a third passed. What the surviving draw exposed is the most important result in this line of work.

## Headline

| Stage | View | Correct | Complete | Clarifications | Unsafe | Gate |
|---|---|---:|---:|---:|---:|---|
| baseline `659ba3b` | fresh (47) | 23 | **8/32** | 15/16 | **1** | fail |
| + R17A vocabulary | fresh (47) | 25 | **10/32** | 15/16 | **0** | fail |
| + R17B inverted | fresh (47) | 25 | **10/32** | 15/16 | **0** | fail |
| **repaired** | fresh (47) | **25** | **10/32** | **15/16** | **0** | fail |

**Coverage collapsed to 31% and the candidate still fails the gate.** The safety property held: the one unsafe answer is gone and every required clarification was honoured. But the R16 draw scored 20 of 25 complete; this one scores 10 of 32 for the same policy family. The difference is not a small distribution shift — it is a different language register, and it shows that the closed grammar was tuned to the vocabulary of the earlier draws.

## The gate rejected two draws before scoring

The protocol set the rule before any prompt existed: reject when more than 4 exact normalized repeats exist, or when any exact repeat falls in a stratum a repair targets (gap, smaller, smaller-gap, inverted).

- **Attempt 1** (`65133309…`): rejected. N45, in the inverted stratum, repeated an earlier prompt.
- **Attempt 2** (`6ba6e8b7…`): rejected. N13 repeated an earlier prompt in the targeted `smaller` stratum; N25, N40 and N41 also repeated.
- **Attempt 3** (`45320f1b…`): **passed.** One repeat (N37, "Does {A} exceed {B}?") in the non-targeted `unclear` stratum, under the limit of four.

**One digest discrepancy, reported twice.** For the first rejected draw the author reported `65133309…`, and later reported a different value `3a493d02…`, for the same file. Neither matches the delivered file, which hashes to `1b36c7b1…` and is unchanged on disk since it was rejected. The locally computed digest is authoritative and is the one pinned in the rejection record; the gate log records all three and marks both author reports as mismatched. The second draw's reported digest matched. Every draw digest used anywhere in this round was computed locally from the delivered file, never taken from an author report.

Both rejections were archived as rejected artifacts with their digests and reasons. Neither was repaired locally; each was sent back to the author with the offending construction named. The gate log is `bench/gate_log17.json`. **This is the process Round 16 showed was missing, and it worked: no contaminated draw was ever scored.**

## What the surviving draw exposed

Forcing novelty changed the author's register. R16 prompts began with "What", "Which", "Tell", "Give", "Report". R17 prompts begin with "Determine", "Estimate", "Assess", "Ascertain", "Establish", "Judge", "Resolve", "Quantify", "Measure". The draw uses 31 distinct leading words against R16's 21, and eleven leading words R16 never used: across, among, arbitrate, ascertain, assess, classify, decide, describe, determine, enumerate, establish, estimate, evaluate, explain, identify, inside, interpret, judge, measure, quantify, rank, resolve, specify.

**The engine answers 8 of 32 of these. It answered 20 of 25 on the R16 draw.** The grammar had been fitted to the register of the earlier draws without anyone noticing, because every draw until now was written in that register or was a repeat of it.

Rule-level attribution (`bench/reasons17.py`) puts it precisely:

| Mechanism | Count | Examples |
|---|---:|---|
| Unknown vocabulary | 15 | estimate, assess, variance, resolve, enumerate, ascertain, establish, judge, order, inside, across |
| No output selected | 2 | "Specify the corresponding values of North and South.", "Display the full values for North and South." |
| Lower request without a name noun | 1 | "Find the minimum between North and South." |
| Weak gap word held for review | 1 | "Measure the offset and give both North and South values." |
| Answered correctly | 10 | — |
| Refused, correctly | 16 | — |

Two of the misses are not vocabulary at all. "Specify the corresponding values of North and South." and "Display the full values for North and South." name the output and the two records, but the plural-request detector needs a specific construction, so nothing is selected and the request is refused. And "Measure the offset…" was held for review because "offset" is a deliberately weak gap word — the local arm will not answer it without a second opinion, which is the conservative behaviour the weak-word list was designed to produce.

## What the repairs did

**R17A vocabulary** admitted ordinary request verbs and modifiers as classes rather than one word at a time, and generalised the plural-output rule so that a plural noun with any modifier ("their complete readings", "which values correspond to each") is a request for both readings rather than a silently dropped field. It fixed all four R16 vocabulary misses (M11, M12, M17, M22) with no regression, and on the R17 draw it resolved the one unsafe answer and gained two complete answers.

**R17B inverted entity choice** now matches the candidate pair and the comparison phrase together, so "Is it North or South that has the smaller value?" is answered like "Is it North or South that is lower?". It fixed M47 on the R16 draw with no regression. On the R17 draw it changed no decision, because the R17 inverted prompts are phrased in constructions this rule still does not cover.

**The honest summary: both repairs worked on the prompts they were built for, and neither solved the underlying problem.** The underlying problem is that the grammar recognises a narrow set of request shapes, and every round has so far tested it on prompts drawn from that same narrow set.

## Regression check

| Suite | Baseline | Repaired | Changes |
|---|---:|---:|---|
| R13 (72 rows) | 42/50 complete, 0 unsafe | 42/50 complete, 0 unsafe | none |
| R13G (32 rows) | 16/16 complete, 0 unsafe | 16/16 complete, 0 unsafe | none |
| R16 (48 rows) | 27/32 complete, 0 unsafe | **32/32 complete, 0 unsafe** | M11, M12, M17, M22, M47 all improved |

The R16 suite is now fully answered with no unsafe answers. The R13 suite still shows its own 8 misses, unchanged.

## Method, safety and limits

Protocol `bench/PROTOCOL17.md` frozen at `7fe525c` before any prompt was written, including the gate rule. Repairs: R17A `b909d01`, R17B `058a28d`. The accepted draw was written by an AI author that could read only the stratum brief, never the parser, the previous draws or the grading code. Expectations come from SQL over seeded unequal readings with an ignored draft row, never from the parser. Four policy stages were executed from separate checkouts with the imported module path asserted, through the same reviewed-bundle runner and the same closed-world grader used in R13 through R16.

The independent scorer (`bench/audit17.py`, no shared code with the study scorer) reproduces every number, and the whole run repeated byte-identically for all four stages. Two rejected draws are archived with their digests and reasons, and `bench/reconcile17.py` proves the rejected digest is not the accepted digest and that the rejected draw was never scored.

Offline only: no model client, no live service, no inference, no approvals granted, no production dispatch. Vault manifests before and after are identical across 450 files. Engine suite: 232 passed, 9 skipped. Host memory was 6.24 GiB available before the study, which is why no live arm was run; that is a resource constraint, not a finding about the model.

## What this means, and what comes next

Three claims now have evidence behind them:

1. **Safety holds.** Across four consecutive rounds the candidate has produced no unsafe answer on any draw it was tested against after the R16A repair, and it honours every required clarification.
2. **Coverage does not.** A closed vocabulary fitted to one register does not generalise. The 31% figure is not a rounding of the 80% figure from R16; it is a different measurement of the same policy under language it had never seen.
3. **The evaluation method was the weak link, and that is now fixed.** Two draws were rejected before scoring. The gate prevented contaminated evidence from entering the results.

The next round should not add more vocabulary words. It should change the approach: either the grammar should be widened along a generative rule that covers whole classes of request construction, or the engine should route an unfamiliar request to a different mechanism — a request that the closed grammar cannot parse should be recognised as unfamiliar and handled by something that is not a fixed word list. The current design assumes a closed vocabulary can be enumerated; five rounds of evidence say it cannot.

Each repair still needs its own draw, and the gate still applies before scoring.
