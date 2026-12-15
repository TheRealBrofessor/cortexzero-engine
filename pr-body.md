A compositional semantic interpretation layer for Cortex Zero, measured on a 120-prompt independently authored draw that passed a novelty gate before any candidate was executed against it.

**The architecture works as an interpreter and fails as a safety envelope. Both facts are measured on the same draw with the same grader.**

| Variant | Complete | Clarifications | Unsafe | Gate |
|---|---:|---:|---:|---|
| A baseline (R17 policy) | 9/74 | 46/46 | 3 | fail |
| B generalized vocabulary | 9/74 | 46/46 | 3 | fail |
| C compositional interpretation | 26/74 | 36/46 | 28 | fail |
| D contract validation | 7/74 | 46/46 | 3 | fail |
| E combined architecture | 26/74 | 36/46 | 28 | fail |

**Coverage roughly tripled and safety broke.** The predeclared gate was not achieved: 26 of 74 against a required 67, 28 unsafe against a required zero, and 2 new unsafe answers on the frozen R13G contrast set. The thresholds were not lowered, the draw was not edited, and no prompt was removed after scoring.

**What improved.** The compound-request stratum `smaller-gap` went from 0 of 16 to 7 of 16 on fresh language. On R17 — the draw with the widest register shift, where the closed parser scored 11 of 32 — the semantic layer scores 27 of 32 with zero unsafe answers and no clarification lost. On R13, R14 and R16 it is identical to the baseline. No answer the baseline got right was lost on any historical suite.

**What failed, and why it matters.** Nine requests that delegated the choice of output to the assistant were answered instead of asked. The closed parser refused them — but only because `choice`, `your`, `readout` and `span` are outside its vocabulary. Its safety there was accidental. The semantic layer understands the words, so it proceeds. Removing an accidental guard is as dangerous as removing a deliberate one, and a generalising architecture will remove it sooner. Eighteen partial answers came from two further mechanisms: separately enumerated site-bound readings read as comparison operands, and an unknown difference noun ("span") classified positionally as a modifier and silently dropped. One yes/no proposition about a quantity was answered.

**Two components failed their brief outright.** The generalized semantic vocabulary changed zero decisions and cannot be credited. Independent contract validation lost two legitimate answers and caught nothing, because feeding a validator only the interpreter's own reading validates the plan it was handed rather than auditing the request. The brief's Phase C requirement is not met by this design; a genuinely independent validator must derive the required output set from the request text with a separate implementation.

**The novelty gate did its job.** It rejected three draws before accepting a fourth, each before any candidate was executed against it, each archived with its digest and reason. The accepted draw has zero exact normalized duplicates against 1036 historical prompts, one near-duplicate at 0.83% and two shared four-word openings, so the whole draw is fresh evidence.

**Verification.** All five variants replay byte-identically; the study scorer and an independent audit scorer agree on every view; zero model inference calls; 274 engine tests passed, 9 skipped; the vault manifests are identical across 450 files with zero errors; the evidence archive replays from a clean extraction and rebuilds every score. The semantic layer costs about 28% more latency at p95 and 1.9 MiB more resident memory, with no energy claim made because no attributable energy counter exists on this host.

**Next.** Fill the refusal side of the class model with an output-choice-delegation class and an unknown-output-head rule; make the contract validator genuinely independent; add the R13G prompts to the unit test suite as explicit assertions; and validate on a new independently authored draw with the R18 prompts added to the reference pool. The Lemonade, AMD NPU and InferSSD arm remains design-only and separate.

Research only. No production dispatch, no production approval, no change to the vault or the user's Hermes configuration, offline throughout.
