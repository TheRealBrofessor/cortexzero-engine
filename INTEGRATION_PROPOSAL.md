# R18 integration proposal — a future hybrid research arm (design only)

**Nothing in this document was implemented, executed or connected.** No Lemonade
instance was contacted, no NPU runtime was exercised, no InferSSD service was
started, no model weight was downloaded, and the working Hermes configuration,
the model files and the system services were not touched. The deterministic
results in this round and the model-assisted results that would come from this
arm are and must remain separate.

## The problem this arm would solve

R18's engine reached its ceiling for a specific reason: a closed domain with a
closed vocabulary cannot be extended safely by adding words. Every new
synonym is a new place for an unknown word to hide an operational constraint.
The measured evidence for that ceiling is in `FAILURES.md`: after the semantic
layer, the remaining refusals are words the grammar has never heard, and the
question they raise is not "which words" but "how does a system decide that a
word it has never seen carries no operational meaning".

That is precisely the question a language model answers well and a rule
engine answers badly. The proposal is therefore not "add an LLM". It is:
**use a model only where the rule engine is structurally unable to decide, and
keep every decision that matters inside a deterministic contract.**

## Architecture

```
 user request
      |
      v
 [ Tier 0 ]  Deterministic knowledge retrieval
      |       - exact and morphological lookup in the reviewed knowledge base
      |       - deterministic workflow matching
      |       - output if the request matches a verified workflow exactly
      v
 [ Tier 1 ]  Cortex Zero semantic interpretation
      |       - semantic classes, typed intent, contract validation
      |       - output if the intent is understood and the contract validates
      v
 [ Tier 2 ]  Model-assisted interpretation (LFM2.5-24B-A2B via Lemonade)
      |       - ONLY when Tier 1 returns ambiguous, and only for interpretation
      |       - the model proposes a typed intent; it never computes a value
      |       - the proposal is re-validated by the Tier 1 contract validator
      v
 [ Tier 3 ]  SSD-backed MoE inference (InferSSD, if compatibility is proven)
              - only for reasoning that genuinely needs a large model
              - never as the interpreter for a deterministic request
```

### The contract is the boundary

A model-assisted interpretation is **not** trusted because it is a model. It is
trusted because it is a typed intent that must pass the same independent
contract validator as a deterministic one. If the validator cannot establish
that every requested operation was satisfied, the answer is a clarification, not
a guess.

This preserves the property R13–R18 spent five rounds establishing: an
apparently complete but wrong or incomplete answer is a failure. A model in the
loop does not get to bypass that.

### Routing rules

| Condition | Tier | Rationale |
|---|---|---|
| A verified deterministic workflow matches | 0 | Knowledge retrieval is free, exact and reproducible. |
| The semantic interpreter reaches `understood` and the contract validates | 1 | No model is needed and no model call is made. |
| The interpreter reaches `ambiguous` with a bounded ambiguity and the host has headroom | 2 | A model may resolve a bounded interpretation choice. The result is re-validated. |
| The request needs reasoning the three outputs cannot express | 3 | Large-model inference, if and only if its compatibility is proven. |
| The interpreter reaches `unsupported` | refuse | A model must not be used to fake support for an unsupported request. |

Escalation depends on measurable requirements and validation failures, never on
the model's own confidence.

## Resource-aware scheduling

The scheduler would evaluate available RAM, shared GPU memory, SSD capacity,
current system load, model size, context requirements and estimated execution
cost, then select the **lowest sufficient tier**. Concretely:

- Tier 0 and Tier 1 run in-process with no model resident.
- A Tier 2 model is loaded only when a Tier 1 ambiguity is actually encountered,
  and unloaded when the session has produced no ambiguities for a bounded window.
- A Tier 3 model is loaded only when a Tier 2 refusal indicates the request
  genuinely needs it, and only when the measured memory budget allows it.
- Concurrent large-model instances are capped at one per host by default.

This is the same discipline the deterministic engine already uses: a reviewed
bundle is required before any plan may execute, and no approval is implied by
availability.

## AMD NPU acceleration

The AMD NPU would sit under Tier 2 and Tier 3 as an execution target, not as a
separate reasoning path. The requirements before any NPU work begins:

1. Confirm the exact NPU model, driver and runtime available on the host.
2. Measure a single-request end-to-end latency and a sustained throughput
   figure for the target model on NPU, and the same on CPU.
3. Compare against the CPU figures already recorded for LFM2.5-24B-A2B in the
   earlier Lemonade and InferSSD studies, so the comparison is like-for-like.
4. Report the measurement, including the case where the NPU is slower.

**No performance claim about the NPU is made in this document.** No NPU
benchmark was run in this round.

## InferSSD compatibility — a precondition, not an assumption

The earlier InferSSD study established that the upstream project targets SSD
expert streaming for MoE models, and that the LFM2.5-24B-A2B-Abliterated GGUF
target's compatibility with the current InferSSD release **has not been
verified**. The upstream documentation describes CPU execution and GPU
acceleration paths; the exact architecture support, quantisation support and
API surface for the LFM target remain to be checked against the pinned release
before any integration is attempted.

The integration sequence, in order, with no step skipped:

1. Pin the InferSSD release or commit and record its digest.
2. Read the installation script before executing it; run it in an isolated
   environment, never system-wide.
3. Verify the model architecture, tensor format, quantisation and runtime
   compatibility for the LFM target **before** downloading any weights.
4. Establish the storage budget and confirm available capacity first.
5. If the LFM target is unsupported, record the precise failure — architecture,
   tensor format, quantisation, runtime or API — and select a documented
   supported MoE model for the SSD path while keeping LFM through Lemonade as a
   separate baseline.
6. **Never compare models as if they were equivalent.** A comparison between
   different weights is a comparison of systems, not of models.

## What would have to be true before any of this is credible

| Requirement | How it would be verified |
|---|---|
| The model-assisted interpreter does not weaken the output contract | The same contract validator runs on model-proposed intents; the accepted-intent rate and the unsafe rate are reported side by side with Tier 1 |
| The model does not make the engine slower in the common case | Tier selection is measured: the fraction of requests served without any model load must not fall |
| The model does not become a hidden dependency | Every run reports model calls, and a run with the model unavailable must still serve the deterministic majority |
| The hybrid does not leak private knowledge | No vault content is transmitted to any external service; the knowledge pathway stays local |
| The NPU actually helps | Measured, with the CPU baseline kept |

## Explicitly out of scope for this round

- Implementing the hybrid.
- Running any model as part of an evaluated experiment.
- Modifying the working Lemonade configuration, model weights, Hermes
  configuration or system services.
- Any production dispatch or approval grant.
- Any claim about energy consumption without an energy measurement.
