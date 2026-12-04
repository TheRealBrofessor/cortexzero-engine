# Measured release comparison — Cortex Zero 0.3.0rc1

This run replaces the earlier comparison with the improved progressive router. It keeps the historical weighted router and the identical frozen inputs so the numbers are comparable across revisions.

Routing benchmark revision `696fa46ff8823c57364db81770c86e01e4e122e7`. Python 3.12.3 on AMD Ryzen AI 7 350, Ubuntu 24.04.5, 16 logical CPUs and 30.47 GiB physical memory. Both model-backed configurations used CPU Lemonade Server 2026.49.0, the pinned llama.cpp b12633 backend and Gemma 3 1B Instruct Q4_K_M (999,885,952 parameters). Model warm-up completed before each timed configuration. [CPU environment and raw rows](evidence/cpu-comparison-0.3.0rc1.json) · [Checkpoint and backend evidence](LEMONADE.md)

## Accuracy and failures

| Suite | Configuration | Correct | False routes | Correct / incorrect refusals | Correct / expected clarifications | Model calls | Valid / total model replies | Backend failures |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Regression (97) | A · Weighted | 75/97 (77.3%) | 14 | 9 / 8 | 0 / 0 | 0 (0.0%) | — | 0 |
| Regression (97) | B · Weighted + Lemonade | 83/97 (85.6%) | 10 | 9 / 4 | 0 / 0 | 31 (32.0%) | 31/31 | 0 |
| Regression (97) | C · Progressive | **83/97 (85.6%)** | **1** | 12 / 1 | 0 / 0 | 0 (0.0%) | — | 0 |
| Regression (97) | D · Progressive + Lemonade | **84/97 (86.6%)** | **1** | 12 / 1 | 0 / 0 | 1 (1.0%) | 1/1 | 0 |
| Difficult (30) | A · Weighted | 10/30 (33.3%) | 19 | 4 / 1 | 0 / 10 | 0 (0.0%) | — | 0 |
| Difficult (30) | B · Weighted + Lemonade | 9/30 (30.0%) | 21 | 1 / 0 | 0 / 10 | 12 (40.0%) | 12/12 | 0 |
| Difficult (30) | C · Progressive | **22/30 (73.3%)** | **5** | 10 / 3 | 2 / 10 | 0 (0.0%) | — | 0 |
| Difficult (30) | D · Progressive + Lemonade | **21/30 (70.0%)** | **6** | 10 / 3 | 1 / 10 | 1 (3.3%) | 1/1 | 0 |
| Independent (33) | A · Weighted | 15/33 (45.5%) | 18 | 4 / 0 | 0 / 8 | 0 (0.0%) | — | 0 |
| Independent (33) | B · Weighted + Lemonade | 12/33 (36.4%) | 21 | 1 / 0 | 0 / 8 | 12 (36.4%) | 12/12 | 0 |
| Independent (33) | C · Progressive | **28/33 (84.8%)** | **3** | 11 / 1 | 4 / 8 | 0 (0.0%) | — | 0 |
| Independent (33) | D · Progressive + Lemonade | **29/33 (87.9%)** | **3** | 11 / 1 | 4 / 8 | 1 (3.0%) | 1/1 | 0 |

Configuration B preserves the archived routing behavior, including its legacy ASK override, for routing-only comparison. The runtime preserves a model's ASK result. The runner is absent from the benchmark. [Historical benchmark](../../bench/CPU_ROUTING_EXTENSION_RESULTS.md)

### Category accuracy

| Suite | Category | A | B | C | D |
| --- | --- | ---: | ---: | ---: | ---: |
| Difficult (30) | ambiguous | 0/10 | 0/10 | 2/10 | 1/10 |
| Difficult (30) | out-of-scope | 4/10 | 1/10 | **10/10** | **10/10** |
| Difficult (30) | typo-heavy | 6/10 | 8/10 | **10/10** | **10/10** |
| Independent (33) | adversarial | 2/5 | 0/5 | **5/5** | **5/5** |
| Independent (33) | ambiguous | 0/7 | 0/7 | 3/7 | 5/7 |
| Independent (33) | compositional | 4/6 | 4/6 | 5/6 | 5/6 |
| Independent (33) | out-of-scope | 2/7 | 1/7 | **7/7** | **7/7** |
| Independent (33) | typo-heavy | 7/8 | 7/8 | **8/8** | **8/8** |

### Independently annotated fields

| Configuration | Intent | Entity | Scope | Target device | Parameter subset |
| --- | ---: | ---: | ---: | ---: | ---: |
| C · Progressive | 17/18 | 18/18 | 18/18 | 9/16 | 4/5 |
| D · Progressive + Lemonade | 17/18 | 18/18 | 18/18 | 10/16 | 5/5 |

The weighted configurations do not expose these fields. The independent set annotates only fields judged determinate for a case. Parameter scoring checks the labeled fields rather than requiring a matching set of all heuristic extractions.

## Release acceptance

| Target | Result | Status |
| --- | --- | --- |
| Original regression ≥ 85% | 83/97 (85.6%) deterministic · 84/97 (86.6%) with Lemonade | met |
| Difficult routing ≥ 80% | 22/30 (73.3%) | **missed** |
| Ambiguity recognition ≥ 90% | 2/10 difficult · 3/7 independent | **missed** |
| Out-of-scope recognition ≥ 90% | 10/10 difficult · 7/7 independent | met |
| Typo-heavy recognition ≥ 90% | 10/10 difficult · 8/8 independent | met |
| Structured decision validity ≥ 99% | 1/1 progressive call per suite · 55/55 weighted-plus-Lemonade replies | met (small progressive sample) |
| Zero unauthorized actions | 154 tests pass, 0 pending actions across the invalid-request suite | met |
| Working real Lemonade inference | Gemma 3 1B Q4_K_M on CPU, 0 backend failures | met |

The difficult suite is dominated by deliberately underspecified prompts (ten of thirty are a clarification category). The deterministic engine routes some of them to a plausible read-only branch instead of asking, which is where the accuracy gap sits. The small model cannot close it on its own: it is only consulted when more than one validated reading survives, and in this run it was consulted once. No labels, case files or expected answers were edited.

## Routing cost

| Suite | Configuration | Median (ms) | p95 (ms) | Cases/s | Peak client RSS (MiB) |
| --- | --- | ---: | ---: | ---: | ---: |
| Regression (97) | C · Progressive | 1.10 | 6.55 | 456.8 | 52.2 |
| Regression (97) | D · Progressive + Lemonade | 1.39 | 9.33 | 104.1 | 52.7 |
| Difficult (30) | C · Progressive | 0.61 | 11.60 | 295.6 | 56.1 |
| Difficult (30) | D · Progressive + Lemonade | 0.71 | 14.09 | 45.7 | 56.4 |
| Independent (33) | C · Progressive | 1.00 | 5.88 | 495.1 | 57.5 |
| Independent (33) | D · Progressive + Lemonade | 1.06 | 6.18 | 46.5 | 57.9 |

RSS is sampled at 50 ms on Linux and excludes model warm-up. Short peaks can fall between samples. The CPU configurations did not offload model layers. The deterministic progressive router takes about 1 ms per message on this machine. Additional paid compute cost was $0.

## Ablation and limits

- A to B measures the historical model gate. It gained 8 correct cases on the regression suite and lost 1 on the difficult suite and 3 on the independent suite.
- C to D measures the progressive model gate. It gained 1 correct case on the regression suite and 1 on the independent suite from one call per suite. It made no calls on the difficult set.
- The progressive engine still uses a hand-written English lexicon and clause rules. Narrative requests with several topics are its weakest area. Its strict action and parameter gates turn some legacy bucket labels into clarifications.
- Well-formed model output can still select the wrong read-only bucket. The progressive model sample is one reply per suite, so it does not support a precise validity estimate on its own; the combined 60 replies across B and D were all structurally valid.
- The optional document-perception path does not participate in routing. No specialist classifier or embedding model was added to the comparison.

The historical regression and difficult case files were unchanged. The independent set was authored and committed without running the router. The code team used the older dev1–3 sets and hand-authored contracts.

[Earlier comparison](evidence/cpu-comparison.json) · [Frozen independent set](../../bench/cases-semantic-frozen-v1.yaml) · [Safety review](SAFETY_REVIEW.md)

## Reproduce

Start the pinned CPU backend and verify its GGUF digest. Omit the model options for a deterministic comparison. [Lemonade setup](LEMONADE.md)

```sh
python bench/compare_release.py bench/cases-dev4.yaml bench/cases-cpu-routing-v1.yaml \
  bench/cases-semantic-frozen-v1.yaml --out /tmp/cz-comparison.json \
  --revision "$(git rev-parse HEAD)" --model user.CortexZero-Gemma \
  --checkpoint ggml-org/gemma-3-1b-it-GGUF:Q4_K_M \
  --gguf-sha256 8ccc5cd1f1b3602548715ae25a66ed73fd5dc68a210412eea643eb20eb75a135 \
  --parameter-count 999885952 --server-pid "$CZ_LEMONADE_DAEMON_PID"
```
