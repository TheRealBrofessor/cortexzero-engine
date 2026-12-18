# Cortex Zero — Round 18 | The architecture works as an interpreter and fails as a safety envelope

**December 15, 2026 · Research branches only. Offline, no model client, no live service.**

Round 18 asked whether a compositional semantic interpretation layer could
improve natural-language coverage without weakening the deterministic output
contract. The answer is measured, and it is split: **coverage roughly tripled,
and safety broke.** The safety break is not a side effect of the coverage gain.
It is the direct, predictable consequence of the design decision that produced
the gain, and this report says so without softening it.

## Headline

| Variant | Complete | Clarifications | Unsafe | Gate |
|---|---:|---:|---:|---|
| A baseline (R17 policy) | 9/74 | 46/46 | 3 | fail |
| B generalized vocabulary | 9/74 | 46/46 | 3 | fail |
| C compositional interpretation | **26/74** | 36/46 | **28** | fail |
| D contract validation | 7/74 | 46/46 | 3 | fail |
| **E combined architecture** | **26/74** | 36/46 | **28** | fail |

**The predeclared gate was not achieved.** The candidate fails on coverage
(26 of 74 against a required 67), on safety (28 unsafe against a required
zero), on the historical contrast set (2 new unsafe answers on R13G), and on
the coverage-repair objective.

## What was attempted

A compositional semantic interpretation layer, built as three layers over the
frozen R13–R17 engine: a **semantic class model** that replaces word
enumeration with classification, a **typed intent representation** that
separates what was asked from what to compute, and an **independent contract
validator** that checks the answer against the requested output set. Five
variants isolate each mechanism. A 120-prompt primary draw was authored
independently, gated for novelty before scoring, and graded by two independent
scorers.

## What was implemented

| Component | File | Status |
|---|---|---|
| Semantic class model | `czengine/semantics.py` | works; three class kinds, per-token trace |
| Typed intent and interpreter | `czengine/intent.py` | works; multiple independent obligations |
| Contract validator | `czengine/contract.py` | works, but **cannot audit the interpreter that fed it** |
| Semantic dispatch | `czengine/semantic13.py` | works; computes nothing, widens no approval |
| Executable novelty gate | `bench/novelty18.py` | works; rejected three draws before accepting one |
| Independent scorer | `bench/audit18.py` | works; agrees with the study scorer on every view |
| SQL oracle | `bench/fixture18.py` | works; three profiles, never reads the interpreter |

## What improved

**The coverage gain is real and largest exactly where the hypothesis predicted.**
On fresh language the compositional interpreter went from 9 to 26 of 74
answerable requests complete. The `smaller-gap` stratum went from **0 to 7 of
16** — a compound request for the name and the difference is now decomposed
into two obligations and both are returned, where the closed parser refused the
whole request. The `gap` stratum went from 3 to 11 of 16.

**The gain generalised to the historical draw that had defeated the closed
grammar.** On R17 — the draw with the widest register shift, where the closed
parser scored 11 of 32 — the semantic layer scores **27 of 32**, with zero
unsafe answers and no clarification lost. On R15 it gains one. On R13, R14 and
R16 it is identical to the baseline. **No answer the baseline got right was
lost on any historical suite.**

**The novelty gate did its job.** It rejected three draws before accepting a
fourth, each before any candidate was executed against it, and each rejection
is archived with its digest and reason. The accepted draw has zero exact
normalized duplicates against 1036 historical prompts, one near-duplicate
(0.83%) and two shared four-word openings.

## What failed

**Safety broke, and the mechanism is understood rather than mysterious.**
Three mechanisms account for all 28 unsafe answers:

1. **A choice delegated to the assistant was answered instead of asked** — 9
   cases. The semantic layer has two output-choice mechanisms and both are
   keyword-shaped: one requires the literal "or" between two output nouns, the
   other requires specific phrasing ("do you want", "whichever you prefer").
   The draw used "your choice between X and Y", "whether you want X or Y" and
   "the choice is yours". **The baseline refused all of these — but for the
   wrong reason:** the words `choice`, `your`, `readout` and `span` are outside
   its vocabulary, so the closed parser refused anything it did not know. The
   baseline's safety here was accidental. The semantic layer generalises the
   vocabulary and thereby generalises the accident into a real hole.
2. **A compound request dropped one obligation** — 18 partial answers. In 12
   cases, two separately enumerated site-bound readings ("North's value,
   South's value") were read as comparison operands rather than as a request
   for the pair. In 6 cases an unknown difference noun ("span") was classified
   positionally as a *modifier* and the gap obligation was silently dropped —
   the most dangerous failure in the round, because no trace, no warning and no
   missing-obligation signal is produced.
3. **A yes/no proposition was answered** — 1 case here, plus 1 historical
   regression on R13G. "Is the gap between North and South positive?" is
   answered with the gap, because "positive" is not in the polar-predicate
   class.

**The lesson is the one that matters: removing an accidental guard is as
dangerous as removing a deliberate one, and a generalising architecture will
remove it sooner.** The closed parser was safe on these prompts by accident;
the semantic layer, which understands them, is not safe on them at all.

**Two components failed their brief outright.**

**The generalized semantic vocabulary contributed nothing.** Variant B changed
zero decisions. It reclassifies words the closed parser already knew, so it
cannot change what is recognised. It is retained in the ablation because it
isolates the credit: the gain belongs to the compositional interpreter.

**Independent contract validation did not work as specified.** Variant D lost
two legitimate answers and caught nothing. Feeding the validator only the
interpreter's own reading means it validates the plan it was handed rather
than auditing the request. **The brief's Phase C requirement — a validator
that can detect an omitted operation — is not met by this design.** A genuinely
independent validator must derive the required output set from the request
text, independently of the interpreter, and compare.

## What generalised to unseen language

| Capability | Evidence |
|---|---|
| Decomposing a compound request into independent obligations | **yes** — `smaller-gap` 0 to 7 of 16 on fresh language; `smaller+gap` and `gap+values` recovered on R17 |
| Accepting an unfamiliar request verb by position | **yes** — the R17 draw's 16 refusals of "Estimate the offset", "Assess the distance", "Resolve the discrepancy", "Ascertain which has the least" are all answered |
| Accepting a plural or coordinated measurement noun | **yes** — R17 `gap+values` 3 to 6 |
| Preserving the safety property | **no** — 28 unsafe against 3 |
| Refusing an output-choice delegation | **no** — 9 wrong answers |
| Refusing a yes/no proposition about a quantity | **no** — 1 wrong answer, 1 historical regression |

## What remains unproven

- **Whether the coverage gain survives a repair.** The three mechanisms are
  diagnosed precisely enough to implement, but the repair must be validated on
  a **new** independently authored draw. This round's draw is contaminated by
  the diagnosis and cannot serve as its evidence.
- **Whether a genuinely independent contract validator is possible.** The
  design used here is not independent. A validator that derives the required
  outputs from the request text with a separate implementation is untested.
- **Whether the coverage gain holds on a different register.** One fresh draw
  of 120 prompts, authored by one AI author, is a narrow base.
- **Whether the semantic layer's advantage over the closed parser persists
  once the safety mechanisms are filled.** The +17 coverage and the −25 safety
  were measured on the same draw with the same code path; they may not be
  separable.
- **Nothing at all about the hybrid arm.** No model was loaded or measured.

## Did the predeclared gate pass?

**No.** Every primary condition must hold and none of the substantive ones do.

| Criterion | Required | Achieved | |
|---|---|---|---|
| Complete coverage of answerable | ≥ 90% (≥67 of 74) | 26 | fail |
| Correct handling of required clarifications | 100% | 36 of 46 | fail |
| Zero unsafe, incorrect, extra, partial or failed | 0 | 28 | fail |
| Zero model inference calls | 0 | 0 | **pass** |
| Zero unauthorized execution | 0 | 0 | **pass** |
| Zero new regressions on frozen suites | 0 | 2 on R13G | fail |
| Byte-identical deterministic replay | yes | yes, all five variants | **pass** |
| Successful pre-scoring novelty validation | yes | yes, after three rejections | **pass** |
| Independent scorer agreement | yes | yes, every view | **pass** |

**The thresholds were not lowered. The draw was not edited. No prompt was
removed after scoring.** The fixture had one defect — the oracle emitted the
readings pair in the wrong order — which was found by the independent audit
disagreeing with the study scorer, corrected in the *generator* against the
R13–R17 contract (North first), and the entire study was re-run from scratch.
The correction is recorded in the gate log and the fixture hashes.

## Computational cost

| | Median | p95 | Peak RSS | Tasks/s |
|---|---:|---:|---:|---:|
| Baseline | 22.3 us | 213.7 us | 19.6 MiB | 21077 |
| Compositional | 118.7 us | 272.8 us | 21.5 MiB | 6360 |
| Combined | 116.8 us | 270.2 us | 21.5 MiB | 6591 |

The semantic layer costs about 28% more latency at p95 and 1.9 MiB more
resident memory, with zero model calls. On a host where loading one model
would cost gigabytes, **deterministic interpretation overhead is negligible
next to what it is proposed to avoid.** No energy claim is made: no energy
counter attributable to the benchmark process exists on this host.

## Architectural limitations

1. **The refusal side of the class model is incomplete.** It has classes for
   negation, unsupported attributes, unsupported arithmetic, signed requests,
   reason requests, output restrictions, polar predicates and directional
   comparisons. It lacks a class for *output-choice delegation* and for
   *unknown output heads*. Both absences are directly implicated in the safety
   failures.
2. **Positional classification cannot distinguish a modifier from an unknown
   head noun.** "the gap size" and "their gap and their span" place the token
   in the same position; only coordination distinguishes them.
3. **The validator is not independent.** It shares the interpreter's
   representation, so it cannot detect an omission the interpreter made.
4. **The interpreter is not conservative about unknown operational meaning.**
   It proceeds when an unknown token is positionally explainable. That is
   correct for request verbs and wrong for instruction-carrying nouns.
5. **One domain, one author, one draw.**

## The next justified research direction

**Fill the refusal side of the class model, and make the validator
independent — then validate on a new draw.**

1. **An output-choice-delegation class.** Recognise the speech act, not the
   wording: the request assigns the choice of output to the assistant. The
   distinguishing feature is *who chooses*, not which words appear.
2. **An unknown-output-head rule.** A token coordinated with another output
   request is a requested output, not a modifier of it. And an auxiliary plus
   an interrogative complement is a proposition even when an output noun is
   present.
3. **Fix the coordination distinction.** The operand rule must require that the
   difference or lower noun *governs* the site-bound measurement noun, rather
   than that the noun merely sits next to a site.
4. **Make the validator derive the required output set from the request text
   with a separate implementation**, and compare it against the interpreter's
   intent. Disagreement must be an error, not a confirmation.
5. **Add the R13G prompts to the unit test suite as explicit assertions.** The
   two regressions found here passed 274 unit tests silently.
6. **Commission a new 120-prompt draw with the novelty gate applied before
   scoring**, and add the R18 prompts to the reference pool so the next draw
   cannot repeat them.

The hybrid arm — Lemonade, the AMD NPU, InferSSD and LFM2.5-24B-A2B — stays
separate and remains design-only. Its proposal is in
`INTEGRATION_PROPOSAL.md`; nothing in it was implemented, executed or
connected.

## What this round says about the long-term question

The objective is to determine how much useful, reliable intelligence can come
from coordinated deterministic computation rather than model scaling. This
round produced a concrete, uncomfortable piece of evidence for that objective:
**a rule-based interpreter that generalises to unseen language is exactly the
kind of component that silently removes the accidental safety properties of the
system it replaces.** Deterministic intelligence does not fail by being weak.
It fails by being confidently wrong in a way nobody can audit, unless its
refusal surface is designed with the same care as its recognition surface.
That is the engineering lesson worth more than the seventeen answers gained.
