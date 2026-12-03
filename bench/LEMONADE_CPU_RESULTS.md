# Lemonade and Ollama CPU routing benchmark

December 3, 2026 · [GitHub Actions run 47063218487](https://github.com/TheRealBrofessor/cortexzero-engine/actions/runs/47063218487) · Tested commit `99f1d36db7c57107bbd641645977802ca8e864ec`

| Router configuration | Correct | False routes | Model calls | Failed model calls | Mean routing latency |
| --- | ---: | ---: | ---: | ---: | ---: |
| Index only | 75/97 (77.3%) | 14 | 0 | 0 | 0.038 s |
| Lemonade + Gemma 3 1B | 82/97 (84.5%) | 12 | 30 | 0 | 0.726 s |
| Ollama + Gemma 3 1B | 83/97 (85.6%) | 11 | 30 | 0 | 0.698 s |

Both backends used the `ggml-org/gemma-3-1b-it-GGUF:Q4_K_M` checkpoint on the same Ubuntu 24.04 GitHub Actions CPU runner. The run used Lemonade Server `2026.49.0~24.04` and Ollama `0.40.19`. Latency is the routing time across all 97 cases, including cases handled by the index alone and excluding the model warm-up. The unit suite reported 54 passed and 9 skipped.

The [97 synthetic development cases](cases-dev4.yaml) are a regression set. Both backends correctly declined 9 of the 12 out-of-scope cases. Ollama scored one additional in-scope case. These results document CPU integration and routing behavior for this checkpoint. The run did not measure peak memory, test the CortexZero fine-tuned routers, or evaluate new prompts.

## Reproducibility

- [Workflow](../.github/workflows/lemonade-benchmark.yml)
- [Lemonade per-case results](scored/2026-12-03-lemonade-gemma-cpu.json)
- [Ollama per-case results](scored/2026-12-03-ollama-gemma-cpu.json)
- [Original workflow artifact](https://github.com/TheRealBrofessor/cortexzero-engine/actions/runs/47063218487/artifacts/15699535354)
