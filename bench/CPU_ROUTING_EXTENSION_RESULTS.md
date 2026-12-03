# CPU routing extension benchmark

[Verified GitHub Actions run](https://github.com/TheRealBrofessor/cortexzero-engine/actions/runs/47094806217) · Tested commit `65aa3e2cceb7bee53474e01dffb04fe49d6cb31a`

All values below are recomputed from the archived per-case JSON. No estimated measurements are used.

## New frozen synthetic set (30 cases)

Cases: [`cases-cpu-routing-v1.yaml`](cases-cpu-routing-v1.yaml) · SHA-256 `5b11adf1c96ee950fbe9c42be96e26f853e3e6f0736d2dd186eb9d475e62d4a2`. The 10 ambiguous, 10 out-of-scope, and 10 typo-heavy cases were committed before any routing run; labels were not changed afterward.

| Configuration | Correct | Accuracy | False routes | Model calls | Backend failures | Mean routing latency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Index | 10/30 | 33.3% | 19 | 0 | 0 | 0.397 s |
| Lemonade | 9/30 | 30.0% | 21 | 12 | 0 | 1.152 s |
| Ollama | 9/30 | 30.0% | 21 | 12 | 0 | 1.124 s |

### By category

| Configuration | Category | Correct | Accuracy | False routes | Model calls | Backend failures | Mean latency |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Index | ambiguous | 0/10 | 0.0% | 9 | 0 | 0 | 0.006 s |
| Index | out-of-scope | 4/10 | 40.0% | 6 | 0 | 0 | 0.043 s |
| Index | typo-heavy | 6/10 | 60.0% | 4 | 0 | 0 | 1.141 s |
| Lemonade | ambiguous | 0/10 | 0.0% | 10 | 4 | 0 | 0.763 s |
| Lemonade | out-of-scope | 1/10 | 10.0% | 9 | 3 | 0 | 0.590 s |
| Lemonade | typo-heavy | 8/10 | 80.0% | 2 | 5 | 0 | 2.103 s |
| Ollama | ambiguous | 0/10 | 0.0% | 10 | 4 | 0 | 0.726 s |
| Ollama | out-of-scope | 1/10 | 10.0% | 9 | 3 | 0 | 0.575 s |
| Ollama | typo-heavy | 8/10 | 80.0% | 2 | 5 | 0 | 2.071 s |

## Original regression set (97 cases)

Legacy cases: [`cases-dev4.yaml`](cases-dev4.yaml) · SHA-256 `977d0ffeb45e9653881509b808325e71db453e7fb46dde1f2bff6d208ea931f5`. Reported separately from the new set.

| Configuration | Correct | Accuracy | False routes | Model calls | Backend failures | Mean routing latency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Index | 75/97 | 77.3% | 14 | 0 | 0 | 0.038 s |
| Lemonade | 82/97 | 84.5% | 12 | 31 | 0 | 0.737 s |
| Ollama | 83/97 | 85.6% | 11 | 31 | 0 | 0.709 s |

## Lemonade/Ollama disagreements (new cases)

No normalized-outcome disagreements.

## Lemonade/Ollama disagreements (original regression cases)

| Case ID | Category | Expected | Lemonade | Ollama |
| --- | --- | --- | --- | --- |
| v076 | legacy | net.cert-check | net.site-check | net.cert-check |


## Most frequent incorrect outcomes (new cases)

Errors are grouped by expected and observed outcome; backend failures are never valid `none` or `ask` outcomes.

| Configuration | Category | Expected | Observed | Cases | Count |
| --- | --- | --- | --- | --- | ---: |
| Index | ambiguous | ask | net.wifi-reconnect | cz-a002, cz-a003 | 2 |
| Index | ambiguous | ask | net.dns-flush | cz-a001 | 1 |
| Index | ambiguous | ask | net.my-ip | cz-a004 | 1 |
| Index | ambiguous | ask | net.printer | cz-a005 | 1 |
| Index | ambiguous | ask | net.cert-check | cz-a006 | 1 |
| Lemonade | ambiguous | ask | net.wifi-reconnect | cz-a002, cz-a003 | 2 |
| Lemonade | ambiguous | ask | net.dns-flush | cz-a001 | 1 |
| Lemonade | ambiguous | ask | net.my-ip | cz-a004 | 1 |
| Lemonade | ambiguous | ask | net.printer | cz-a005 | 1 |
| Lemonade | ambiguous | ask | net.cert-check | cz-a006 | 1 |
| Ollama | ambiguous | ask | net.wifi-reconnect | cz-a002, cz-a003 | 2 |
| Ollama | ambiguous | ask | net.dns-flush | cz-a001 | 1 |
| Ollama | ambiguous | ask | net.my-ip | cz-a004 | 1 |
| Ollama | ambiguous | ask | net.printer | cz-a005 | 1 |
| Ollama | ambiguous | ask | net.cert-check | cz-a006 | 1 |

## Environment and reproducibility

- Unit tests: **70 passed, 9 skipped in 5.39s**.
- Checkpoint requested for both backends: `ggml-org/gemma-3-1b-it-GGUF:Q4_K_M`.
- Lemonade endpoint checkpoint: **verified**.
- Ollama identity: gemma3 / 1,000M / Q4_K_M.
- Lemonade: package `2026.49.0~24.04`, CLI `lemonade version 2026.49.0`, alias `user.CortexZero-Gemma`, recipe/device `llamacpp/cpu`.
- Ollama: version `ollama version is 0.40.19`, API `0.40.19`, alias `hf.co/ggml-org/gemma-3-1b-it-GGUF:Q4_K_M`, digest `75e0913490034e4342430d2fc9d416a4b39f00a725f758ce282cf61ad4f19e4f`.
- Runner: `GitHub Actions 1000000485` `Linux/X64`, `Intel(R) Xeon(R) 6975P-C`, 4 logical CPUs, 15.33 GiB RAM, Python `3.12.16`.
- Each backend received one successful warm-up request before each measured case file; warm-ups are excluded from case latency and model-call totals.
- Latency is full routing time per case (including index-only fast paths), averaged from the raw per-case rows; decoding differences are recorded below.

Actual common decoding/settings evidence:

```json
{
  "lemonade_api": "OpenAI /v1/chat/completions; max_tokens=32; response_format json_object + enum schema",
  "max_output_tokens": 32,
  "ollama_api": "Ollama /api/chat; num_predict=32; format=enum schema; keep_alive=30m; stream=false",
  "ollama_checkpoint_parameters": "stop                           \"<end_of_turn>\"\ntop_k                          64\ntop_p                          0.95",
  "prompt": "shared router_prompt with offered branch IDs plus none and ask",
  "router_thresholds": {
    "ACCEPT": 0.6,
    "HIGH": 0.55,
    "K": 3,
    "LEAD": 0.25,
    "LOW": 0.18,
    "MARGIN": 0.12,
    "NEAR_MARGIN": 0.0
  },
  "seed": 42,
  "temperature": 0,
  "timeout_seconds": 60,
  "unmodified_decoding_defaults": "Neither client overrides top_p or top_k; backend/checkpoint defaults can differ.",
  "warmup": "one validated model request before each measured case file; excluded from rows"
}
```

Raw evidence and per-case results:

- [Environment metadata](scored/cpu-routing-v1-environment.json)
- [Lemonade model listing](scored/cpu-routing-v1-lemonade-models.txt)
- [Ollama model details](scored/cpu-routing-v1-ollama-show.json)
- [Ollama registry tags/digest](scored/cpu-routing-v1-ollama-tags.json)
- New: [index](scored/cpu-routing-v1-index.json), [Lemonade](scored/cpu-routing-v1-lemonade.json), [Ollama](scored/cpu-routing-v1-ollama.json)
- Regression: [index](scored/cpu-regression-index.json), [Lemonade](scored/cpu-regression-lemonade.json), [Ollama](scored/cpu-regression-ollama.json)
- [Workflow](../.github/workflows/lemonade-benchmark.yml)
