# R18 ablation: what each component actually contributed

The five variants were run against the same fixture, the same reviewed bundle
and the same grader. Only the mechanism differs. The table below is the whole
ablation result.

| Variant | Mechanism | Complete | Clarified | Unsafe | Verdict |
|---|---|---:|---:|---:|---|
| A | R17 baseline, closed vocabulary | 9/74 | 46/46 | 3 | reference |
| B | generalized semantic vocabulary | 9/74 | 46/46 | 3 | **no effect** |
| C | compositional grammatical interpretation | 26/74 | 36/46 | 28 | coverage +17, safety −25 |
| D | independent output-contract validation | 7/74 | 46/46 | 3 | **no coverage effect, −2 complete** |
| E | combined architecture | 26/74 | 36/46 | 28 | identical to C |

## B — the generalized semantic vocabulary contributed nothing

Variant B changed zero decisions on the validation draw. It reuses the R17
parser's word lists with the class model applied to them, and the class model
does not change which words are recognised. **The component cannot be credited
with any improvement, because there is no improvement.** It is retained in the
ablation because it isolates the claim: the gain in C comes from the
compositional interpreter, not from reclassifying words.

The class model is nevertheless load-bearing for C, because C uses it to decide
token roles. B without C is inert; C without B is not expressible.

## C — the compositional interpreter produced the coverage gain and the safety loss

**+17 complete answers** (9 to 26 of 74). The gain is concentrated where the
architecture was designed to help:

| Stratum | A | C | Change |
|---|---:|---:|---|
| gap | 3 | 11 | +8 |
| smaller | 6 | 7 | +1 |
| smaller-gap | 0 | 7 | +7 |
| values | 0 | 1 | +1 |

The `smaller-gap` stratum going from 0 to 7 is the clearest evidence for the
architectural hypothesis: a compound request for the name and the difference is
now decomposed into two obligations and both are returned, where the closed
parser refused the whole request.

**−10 clarifications and +25 unsafe answers.** The loss is not a side effect;
it is the direct consequence of the same design decision. The closed parser
refused anything containing a word outside its vocabulary. The semantic
interpreter classifies an unknown word positionally and proceeds. On this draw
that means it proceeds on requests where the unknown word carries an
operational instruction — "your choice", "your pick", "whether you want",
"span" — and answers them.

**The mechanism is not a bug in the class model. It is the class model's
missing refusal class.** The semantic layer has refusal classes for negation,
unsupported attributes, unsupported arithmetic, signed requests, reason
requests, output restrictions, polar predicates and directional comparisons.
It has no class for *a request that delegates the choice of output to the
assistant*, and it has no class for *a difference noun the vocabulary does not
know*. Both are absences in the refusal side of the design, and both are
fillable.

## D — independent contract validation made things slightly worse and caught nothing

**−2 complete answers** (9 to 7) and no change in unsafe answers. Variant D
applies the contract validator on top of the baseline, but the baseline's
refusals are not interpreted, so the validator has nothing to check: it sees a
`clarified` decision with an `understood` intent and converts two legitimate
answers into refusals.

**This is the most informative negative result in the round.** Independent
validation cannot detect omissions if it is fed only the interpreter's own
reading of the request. It has to be able to disagree with the interpreter, and
in variant D the interpreter is the baseline's closed parser, which does not
expose an intent structure at all.

The validator does work as designed when it is given a typed intent (variant
E): it is what turns "the plan lost an obligation" into a refusal rather than a
partial answer. But in E the typed intent comes from the same component that
produced the omission, so the validator confirms the interpreter rather than
auditing it.

**The honest conclusion: variant D as specified cannot fulfil the brief's
Phase C requirement.** A validator that audits the plan it was given is not an
independent check on the interpretation. Independence has to come from the
request text, not from the interpreter's output. That is a design correction
for the next round.

## E — the combination adds nothing over C

E is identical to C on every measure: 26/74 complete, 36 clarifications,
28 unsafe. The contract validator never fires, because the semantic dispatch
path validates against the same intent that selected the plan. **The
components are not independent, and E is not evidence of anything C does not
already show.**

## What the ablation establishes

| Claim | Verdict |
|---|---|
| Compositional interpretation improves coverage on unseen language | **supported** — +17 complete, concentrated in the compound strata |
| Generalizing the vocabulary alone improves coverage | **not supported** — zero decisions changed |
| Independent contract validation catches omissions | **not supported in D** — it cannot audit an interpreter it does not share a representation with |
| The semantic architecture preserves the safety property | **contradicted** — 28 unsafe against 3 |
| Combining the mechanisms is better than either alone | **not supported** — E equals C |

The architecture works as an interpreter and fails as a safety envelope. Both
statements are backed by the same draw, the same grader and the same fixtures.
