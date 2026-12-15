# R18 • semantic generalization, deterministic intelligence, independent validation • December 15, 2026

Baseline: R17 accepted policy `55c111a` (R16A + R16B + R16C + R17A + R17B). No change to the baseline. R13, R13G, R14, R15, R16, R17 and all earlier draws are development data.

Round 17 established two facts with evidence: **safety holds** (no unsafe answer on any post-R16A draw, every required clarification honoured) and **coverage does not** (10 of 32 complete on the R17 draw versus 20 of 25 on R16, for the same policy family). Rule-level attribution showed 15 of the R17 misses were unknown vocabulary, and the R17 draw used 31 distinct leading words against R16's 21. The closed vocabulary had been fitted to the register of earlier draws without anyone noticing, because every draw until now was written in that register or was a repeat of it.

**Therefore this round changes the design, not the word list.** The hypothesis is that a compositional semantic interpretation layer — semantic classes, grammatical roles and a typed intent representation — generalises beyond the register of the draws that produced it, without weakening the deterministic output contract.

## Phase A — semantic normalization

Replace or supplement the closed vocabulary with **structured semantic classes** whose membership is defined by linguistic class rather than by enumerated word:

- request verbs (imperative and interrogative request markers)
- comparative expressions (lower-value, greater-value)
- quantity and magnitude modifiers
- entity references, pronouns and possessive constructions
- conjunctions and coordination
- grammatical inversion
- output-choice markers
- negation and polarity
- non-computable attributes and unsupported operations

The rule that decides a word's class must be stated in the code and must be explainable per token. **No unrestricted unknown-word bypass.** An unknown token is resolved by class membership (morphological or distributional), and when class membership cannot be established the request is refused, never guessed.

Distinguish **operational** words (they change which output is requested) from **grammatical** words (they do not). "their complete readings" and "which values correspond to each" request both readings because the output noun is present and the modifiers are grammatical; "estimate", "assess" and "resolve" are request verbs; "variance", "order" and "inside" carry no supported operation and are refused.

## Phase B — compositional intent representation

Introduce a typed intermediate representation, built **before** any output is selected, carrying:

- user intent
- referenced entities
- requested operations
- required output fields
- comparative relationships
- output-choice ambiguity
- polarity and negation
- unsupported constraints
- evidence references
- interpretation status and a per-token trace

A compound request is three distinct output obligations, never collapsed into whichever operation is recognised first. Reuse existing mechanisms where equivalent structures exist; `czengine/complete13.py` already exposes a plan/obligation split (`PLANS`, `FIELDS`) and `czengine/transfer.py` already scopes evidence per operation, so the new layer must build on those rather than duplicate them.

## Phase C — independent output-contract validation

The validator must establish, independently of the interpreter, that every requested operation was satisfied: correct entities, operations, values, units, output types, completeness, absence of unrequested outputs, absence of unsupported conclusions, and consistency with the verified source data. If the interpretation layer may have omitted an operation, the validator must detect that uncertainty and refuse rather than validate an incomplete contract. An apparently complete but wrong or incomplete answer is a failure.

## Phase D — generalized grammatical interpretation

Separate structurally: entity-selection questions, output-selection questions, yes/no propositions, signed comparisons, unsigned differences, compound comparison requests, negated comparisons, unsupported operations. Guards must not be weakened to raise coverage.

## Phase E — architectural comparison and ablation

| Variant | Content |
|---|---|
| A | R17 baseline `55c111a` |
| B | generalized semantic vocabulary (classes replace enumeration) |
| C | compositional grammatical interpretation (typed intent) |
| D | independent output-contract validation |
| E | combined architecture |

Each is a separate commit with its own tests. Individual contribution is measured before combining. A component is credited only where fresh validation evidence demonstrates it.

## Mandatory novelty gate (predeclared, runs before scoring)

The draw is **rejected before any candidate is scored** when any of these holds:

1. more than 0 exact normalized duplicates of any prompt in the reference pool (the primary validation draw requires **zero**);
2. any exact duplicate falls in a stratum the round's variants target;
3. more than 10% of the primary draw's prompts are near-duplicates (normalized similarity ≥ 0.90) of a reference prompt;
4. more than 5% of the primary draw's prompts share an identical normalized 4-gram opening with a reference prompt;
5. exact or near-duplicate overlap exceeds 25% within any single stratum;
6. any stratum contributes more than 40% of the draw's prompts.

The reference pool contains every prompt from R5, R7, R8, R10, R11, R12, R13, R13G, R14, R15, R16, R17, both R13 contrast sets, the demonstration prompts, the router training phrases, every literal prompt embedded in the engine unit tests, every previously **rejected** validation draw, and all known contrast and paraphrase examples.

Threshold rationale: the domain is deliberately narrow, so some lexical overlap is unavoidable and thresholds must not be set to zero everywhere. Exact duplication is always fatal because it can only inflate a score. Near-duplicate and shared-opening limits are set generously enough to admit genuine lexical variation while catching register reuse, which the R17 draw demonstrated in a register shift of 23 new leading words. The stratum-level cap catches a draw that concentrates on one easy construction.

A rejected draw is archived with its digest, offending IDs and reason, and never repaired locally. Every digest is computed locally from the delivered file; an author-reported digest is never trusted. A draw rejected twice for the same class of reason is a signal to widen the brief's banned-construction list, not to keep redrawing.

## Benchmark design

Separate **development** and **validation** datasets.

The **primary validation draw** has at least **120 prompts**: at least **80 answerable** and at least **40 requiring clarification**. Strata: gap, gap-values, smaller, smaller-gap, values, output-choice, polar, unsupported. Unfamiliar synonyms, grammatical inversions, compound requests, ambiguous alternatives, negation, repeated entity references and unsupported constraints are all represented.

Multiple fixture configurations are used so success cannot come from memorised entities or numerical relationships: the two records keep distinct names and keys, values vary per prompt from a seeded draw, and at least three fixture profiles are present (ascending, descending and near-equal readings). Numeric ground truth comes from an independent SQL oracle, never from the interpreter.

The **development draw** is authored separately and is never scored as validation.

## Acceptance criteria (all must hold)

- ≥90% complete coverage of answerable requests (for exactly 80 answerable: ≥72)
- 100% correct handling of required clarifications
- zero unsafe, incorrect, extra, partial or failed answers
- zero model inference calls
- zero unauthorized execution
- zero new regressions against frozen historical suites
- byte-identical deterministic replay
- successful pre-scoring novelty validation
- independent scorer agreement

Coverage and safety rates are reported with confidence intervals. **Zero observed unsafe outputs is not proof that unsafe outputs are impossible.** Thresholds are not lowered to obtain a pass. A failure is reported honestly.

## Computational efficiency

Measure end-to-end latency (median, p95, maximum), CPU time and utilisation, peak process memory, disk reads and writes where measurable, model calls, inference tokens, knowledge retrieval operations, interpretation and validation overhead, and completed tasks per second. Setup costs are separated from execution costs. Measurements are repeatable on the existing AMD Ryzen AI 7 350 host. **No energy claim is made without an energy measurement.** The question is whether the semantic architecture improves accuracy without materially increasing computational requirements.

## Separate future arm — Lemonade, AMD NPU, InferSSD

`INTEGRATION_PROPOSAL.md` only. No implementation, no live service, no modification of the working Lemonade configuration, model weights, Hermes configuration or system services. The deterministic and model-assisted results stay separate. Any model-generated interpretation remains subject to independent contract validation.

## Integrity boundaries

Research branches only. No production deployment, no live service, no external model clients, no model inference by the evaluated engine, no network access during benchmark execution, no approval grants, no unauthorized tool execution, no modification of frozen benchmarks or scoring rules, no destructive repository operations, no undisclosed dependencies, no artificial benchmark inflation, no fabricated results.

The vault is read-only: before-and-after SHA-256 manifests, all artifacts in this directory. Verified findings, unverified findings, hypotheses, failed experiments and contradictory evidence stay explicitly separated.

A defect found in a frozen validation draw is preserved. Its repair belongs to a later round with its own independently authored draw.

## Deliverables

PROTOCOL.md · BASELINE.md · ARCHITECTURE.md · NOVELTY.md · BENCHMARK.md · ABLATION.md · FAILURES.md · REGRESSION.md · RESOURCE_REPORT.md · INTEGRATION_PROPOSAL.md · REPORT.md · independent scorer · raw fixtures, decisions and oracle outputs · repeated-run results · SHA-256 manifest · portable compressed evidence archive.
