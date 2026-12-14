# Remember the method. Recheck the facts.

Research branch · December 13, 2026 · not a released backend or a replacement for the 1B router.

The earlier phrase matcher answered **Dadade** when R5-08 asked how many units to add. A name can be factually correct and still be the wrong type of answer. Here a reviewer binds one phrase, resolved file path and ordered pair of IDs to a built-in method. A subsequent question requires the reviewed result type and the same site identities. It reads current evidence, not a saved answer. A new paraphrase needs its own approval. This does not learn arbitrary tasks or prove that a reviewer chose the right operation.

## Reproduce locally

From the repository root on Linux, use Python 3.10+ in a fresh virtual environment. The examples below use synthetic data only. Use a new private working directory outside any vault for mutable state.

```sh
python -m pip install -e .
work=$(mktemp -d)
cp examples/sites.md "$work/sites.md"
q='How many units would equalize Dadade and Banedi by topping up the smaller site?'
cz-memory --db "$work/a.db" approve "$work/sites.md" X108 Y308 "$q" topup 34
cz-memory --db "$work/a.db" ask "$work/sites.md" X108 Y308 "$q" quantity
```

The response includes tier 0, result 34, the approval event, source digest and lines 2 and 1. In the **copy**, replace `Dadade X108 verified 52` with `Dadade X108 verified 70`. Ask again: 16. Append the old verified row alongside the new one: the result must be withheld (`conflict`, exit 1). Restore a single current record before a new approval. See also:

```sh
cz-memory --db "$work/a.db" history
cz-memory --db "$work/a.db" revoke "$work/sites.md" X108 Y308 "$q"
python bench/replay_memory.py
python -m pytest -q
```

Install pytest separately in the test environment. `smaller` returns a `site` name instead of a `quantity`; a tie has no unique smaller site. `topup` returns zero on a tie. Approval checks one expected example. Use unambiguous examples and test contrasts: one successful calculation cannot prove intent. SQLite events include local paths, normalized questions, operation, version, source metadata on successful reads and failure reasons. Protect the database like the input. Events are append-only by convention, not tamper-proof. No model can automatically authorize a mapping. Changes to the procedure module invalidate approvals. Matching folds case and whitespace but not punctuation. Failure is a request for review, not permission to guess.

Use a trusted UTF-8 ledger, at most 1 MiB, one `Name ID verified COUNT` or `Name ID draft COUNT` per line as in [sites.md](../examples/sites.md). Blank lines are accepted. Other prose, duplicate verified names or IDs anywhere, missing operands, changed identities, negative numbers and unknown formats block the answer. Draft values never count. A verified label is an assertion by the file owner, not a truth check. There is no automatic date ordering or vault-wide scan. Nothing executes from a note. Keep the DB separate from sources. A digest identifies the bytes read, not their validity or freshness after reading.

## Inference boundary

`cz --backend inferssd --model CZ-LFM ask "my wifi says connected but nothing loads"` opts into an already supervised server on 127.0.0.1:18081. The router can resolve a request without calling it. `lemonade` uses 13305; `ollama` and `light` use 11434, with the latter an alias for a compact Ollama model. Omit `--backend` for legacy behavior. The explicit CLI is not the scheduler. Do not use it with private notes. The default Hermes provider is unchanged.

[LocalBackend](../czengine/model.py) exposes discovery, model presence, bounded non-streaming requests, schema/tool payloads, timing and best-effort socket cancellation. An advertised model is not proof of residency. Launch and stop single-model InferSSD externally. Provider-specific lifecycle methods are explicit, not automatically tested or invoked. Streaming and multi-step tools were tested at the server API, not via this client. Ollama was unavailable for live comparisons.

[Adaptive admission](../czengine/adaptive.py) is opt-in and Linux-specific. Pass `Reviewed(memory, note, pair, kind)` to `dispatch` as the `evidence` keyword. The dispatcher runs `Memory.ask` for the actual question at use time. Older evidence dictionaries raise `TypeError`; nonanswers raise `ReviewRequired` rather than calling a model. See the updated example as shown in [the replay](../bench/replay_memory.py). Do not pass an unresolved conflict to model fallback. For separate routing work, supply measured peak memory including context, token estimate, complexity floor, verified compatibility, available GPU memory and externally managed clients. The selector checks RAM headroom, free disk, CPU load, swap occupancy, context and estimated cost, preferring eligible lower tiers. Increment the failed tier only after objective validation fails. A cooperative lock is not a machine-wide resource limit. Use supervised process limits and a host pressure watchdog: local servers can load on demand, and startup snapshots cannot prevent later pressure. No autonomous weight loading, GPU scheduling experiments or expert selection control are claimed.

## What was measured

Historical research checkout, not a rerun of model generation on this port. CPU: Ryzen AI 7 350, 8 threads, about 30 GiB RAM, PCIe NVMe. [InferSSD tag 261211.614](https://github.com/wici-ai/inferssd/tree/875de804fb0ac92f9ea76cc09bc807a680f4e75c) vs Lemonade 2026.50.10. [LFM2.5-24B-A2B-Abliterated GGUF Q4_K_M](https://huggingface.co/alexwkleung/LFM2.5-24B-A2B-Abliterated-GGUF/tree/c96082f8b2c18d2f086013ae51edc171d6010a40), SHA-256 `ed9be86be844d32bee1d810278b4f25bd27c36a2f8b096cbddb27c95b03a6b75`. **Stock failed**: missing `blk.2.exp_probs_b`. The [experimental patch](../bench/lfm-bias.patch) checks the `.bias` spelling first with a mandatory legacy fallback. Apply only to the pinned upstream checkout. The CPU build target was `inferssd-server`, not `llama-server`. Other quants and the legacy fallback remain unverified. No vendor benchmark was reproduced.

- Pilot: warm expert hits did not eliminate prefill reads. Server counters are not physical NVMe bytes. No forced OS cold-cache measurement. Initial repacking trials created host swap pressure despite per-service swap limits. GPU toolchains were unavailable. A separate 65,536-context server returned a basic Hermes agent response; this is not full-window validation or an end-to-end Hermes tool-loop test.
- Crossover: Lemonade / patched InferSSD / patched InferSSD / Lemonade, one excluded warmup each, 8 GiB service cap, no repacking, 4,096 context, one slot, no prompt reuse, temperature zero, seed 42, max 48. All 36 measured calls returned 26 tokens. At 26, 159 and 543 prompt tokens the respective end-to-end central timings were 1.035 vs 1.838, 1.487 vs 3.037 and 2.860 vs 7.694 seconds including discovery. Lemonade was faster in all 18 pairs. One padded workload, not general throughput.
- Development trial: selecting records plus rules reduced calls from eight to three on eight questions. In a separate 24-case trial, rules got 16 correct and deferred eight. Each hybrid recovered one additional answer. These are different tasks, not a cumulative accuracy score.
- Fresh [18 synthetic inventory cases](../bench/cases5.json): 14 answerable, four requiring clarification. Local rules made 13 correct decisions (nine answers, four clarifications); each backend made two directly and eight by proposing an operation. Direct and proposed prompts differed. Rejections and unnecessary questions count as incorrect. The [reduced decisions](../bench/decisions.json) permit offline rescoring, not reconstruction of model output or latency. No raw host logs are bundled.
- Post-failure regression: the replay approves two phrases against R5-08, then changes one count through 0–99 while the other stays at 86. All 100 recomputations matched, and a duplicate was deferred. The loop measures opening local memory, reading evidence, writing an event and tier selection, excluding the fixture rewrite. No clients are registered. This tests a reviewed method, **not** generalization or a speedup against model generation. Keep these numbers separate from the existing routing benchmarks.

Rollback: stop using the optional commands and switch back to the previous engine checkout/environment. No existing pack, model file, vault note, system setting or provider needs migration. Archive the private history separately if needed.
