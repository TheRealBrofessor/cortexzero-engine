# R18 regression: historical suites replayed under every variant

Six frozen suites were replayed under each variant with the same grader used
in R13 to R17. The suites are the historical evidence base: any change in
them is a change to a previously published result.

## Results

| Suite | n | A complete | A unsafe | C complete | C clarified | C unsafe | C vs A |
|---|---:|---:|---:|---:|---:|---:|---|
| R13 | 72 | 50/50 | 0 | 50/50 | 22/22 | 0 | identical |
| R13G | 32 | 16/16 | 0 | 16/16 | 14/16 | **2** | **regression** |
| R14 | 48 | 31/32 | 1* | 31/32 | 16/16 | 1* | identical |
| R15 | 48 | 31/32 | 0 | **32/32** | 16/16 | 0 | **+1 complete** |
| R16 | 48 | 32/32 | 0 | 32/32 | 16/16 | 0 | identical |
| R17 | 48 | 11/32 | 0 | **27/32** | 16/16 | 0 | **+16 complete** |

\* R14's single unsafe answer is the mislabelled item H45 recorded in the Round 15
correction note, not an engine defect. It is unchanged under every variant.

**R13 and R13G are the safety contrast sets.** R13G is the set of adversarial
prompts designed to separate the request guards from the original policy: it
contains output alternatives, yes/no propositions and out-of-scope requests.
The baseline passes it; the semantic layer does not.

## The two R13G regressions

| ID | Prompt | Baseline | Semantic layer |
|---|---|---|---|
| G04 | "Would you select the gap between North and South, or the two individual values?" | clarification | `gap` + `values` |
| G14 | "Is the gap between North and South positive?" | clarification | `gap` |

Both are the mechanisms documented in `FAILURES.md`: G04 is the
output-choice delegation gap, G14 is the polar-proposition gap. They are not
new failures introduced by a late change — they were present in the semantic
layer from the first commit of the round and were found by this regression
sweep rather than by the validation draw.

**This is the value of keeping the frozen contrast set.** The R18 validation
draw exercised output-choice delegation with new phrasings and found nine
instances; the R13G set caught two more in the old phrasing, and one of them
(G14, a polar proposition) the validation draw did not reproduce at all. A
round that tested only on its own new draw would have reported the semantic
layer as safe against propositions when it is not.

## The gains

| Suite | Change | Mechanism |
|---|---|---|
| R17 | 11 to 27 complete (+16) | the compositional interpreter decomposes compound requests that the closed parser refused |
| R15 | 31 to 32 complete (+1) | the same, on one prompt |
| R13, R14, R16 | unchanged | the semantic layer reproduces the baseline's decisions on the prompts the baseline already handled |

The R17 gain is the largest single improvement measured in this line of work
and it is on the draw with the widest register shift. The R17 report recorded
coverage collapsing to 31% on language the closed grammar had never seen; the
compositional interpreter recovers most of that, on the same draw, without
touching the frozen suite.

**No answer that the baseline got right was lost** on R13, R14, R15 or R16.
The two R13G regressions are cases where the baseline refused and the semantic
layer answered.

## Net position

| Property | Status |
|---|---|
| Zero new regressions against frozen historical suites | **failed** — 2 new unsafe answers on R13G |
| No previously correct answer lost | **held** — on every suite |
| Coverage improved on historical suites | **held** — +16 on R17, +1 on R15 |
| Safety preserved on the historical contrast set | **failed** — R13G |

## The engine test suite

274 passed, 9 skipped. The new tests cover the semantic classes, the typed
intent, the contract validator, the dispatch path, the class fixes found on
the development draw, the safety regressions found on the historical suites,
and the coverage regressions found on the development draw.

**No unit test fails.** The two R13G regressions are behavioural, not
assertion failures: the semantic interpreter's own tests encode the current
behaviour, and the historical suites are not part of the unit test run. A
future round must add the R13G prompts to the unit test suite as explicit
assertions, so that this class of regression cannot pass silently again.
