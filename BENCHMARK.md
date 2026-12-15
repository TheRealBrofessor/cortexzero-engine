# R18 benchmark results

Primary draw: 120 independently authored prompts, 74 answerable and 46 requiring
clarification, eight strata, three fixture profiles, SQL-derived ground truth.
The draw passed the novelty gate before any candidate was executed against it
(zero exact normalized duplicates, one near-duplicate at 0.83%, two shared
four-word openings). **The whole draw is fresh**, so the "all" view and the
"fresh" view are identical.

## Headline

| Variant | Correct | Complete | Clarifications | Unsafe | Gate |
|---|---:|---:|---:|---:|---|
| A baseline (R17 policy) | 55/120 | **9/74** | 46/46 | **3** | fail |
| B generalized vocabulary | 55/120 | **9/74** | 46/46 | **3** | fail |
| C compositional interpretation | 62/120 | **26/74** | 36/46 | **28** | fail |
| D contract validation | 53/120 | **7/74** | 46/46 | **3** | fail |
| E combined architecture | 62/120 | **26/74** | 36/46 | **28** | fail |

**The candidate does not pass the gate.** Coverage for the semantic variants is
better than the baseline (26/74 = 35% against 9/74 = 12%), and safety is
dramatically worse (28 unsafe against 3). Both facts are the round's result.

## Per stratum

| Stratum | n | Label | A complete | A unsafe | C complete | C clarified | C unsafe |
|---|---:|---|---:|---:|---:|---:|---:|
| gap | 16 | gap | 3 | 0 | 11 | 0 | 0 |
| gap-values | 16 | gap+values | 0 | **3** | 0 | 0 | **12** |
| smaller | 16 | smaller | 6 | 0 | 7 | 0 | 0 |
| smaller-gap | 16 | smaller+gap | 0 | 0 | 7 | 0 | **6** |
| values | 10 | values | 0 | 0 | 1 | 0 | 0 |
| output-choice | 16 | ask | 0 | 0 | 0 | 7 | **9** |
| polar | 14 | ask | 0 | 0 | 0 | 13 | **1** |
| unsupported | 16 | ask | 0 | 0 | 0 | 16 | 0 |

The semantic layer is clearly better at the two single-output strata it can
reason about (gap 3 to 11, smaller 6 to 7) and clearly worse at everything
that requires a compound request or a refusal.

## Coverage against the predeclared gate

The gate requires at least 90% of answerable requests answered completely. For
74 answerable requests that is at least 67.

| Variant | Complete | Required | Result |
|---|---:|---:|---|
| A | 9 | 67 | fail |
| B | 9 | 67 | fail |
| C | 26 | 67 | fail |
| D | 7 | 67 | fail |
| E | 26 | 67 | fail |

No variant comes close. The baseline's 3 unsafe answers are three partial
answers in the `gap-values` stratum; the semantic variants' 28 are 18 partial
answers and 10 wrong answers.

## Clarifications

All 46 clarification prompts are handled correctly by the baseline, and 36 of
them by the semantic layer. The 10 the semantic layer answers instead of
asking are the failure described in `FAILURES.md` mechanism 1.

## Fixture independence

| Property | Value |
|---|---|
| Profiles | 40 ascending, 40 descending, 40 near-equal |
| Lower site | North 22, South 10 (of the 32 that request a name) |
| Zero-gap answerable cases | none |
| Gap values | 1 to 706, 39 distinct |
| Distinct value pairs | 26 of 26 |
| Draft rows | present and ignored by every policy |

## Determinism and verification

| Check | Result |
|---|---|
| Repeat run, all five variants | byte-identical |
| Study scorer vs independent audit | agree on every view |
| Model inference calls | 0 in every variant, asserted in the harness |
| Engine test suite | 274 passed, 9 skipped |

## Confidence intervals

For 74 answerable requests, the Wilson 95% interval on the semantic variant's
26/74 complete rate is approximately 25% to 46%. The baseline's 9/74 gives
approximately 7% to 22%. The intervals do not overlap, so the coverage
difference is real. For unsafe outputs the same interval on 3/120 is
approximately 0.7% to 8.5% and on 28/120 approximately 15% to 34%; they do not
overlap either. **Zero observed unsafe outputs on the baseline is not proof
that unsafe outputs are impossible** — the baseline still produced three.
