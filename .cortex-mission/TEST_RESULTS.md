# Test results

- Full suite: 154 passed, 11 skipped, 0 failed (11.0 s). The skips are the absent draft `family-camping` pack.
- Pack validation: 2 packs, 0 errors, 0 warnings.
- Wheel `czengine-0.3.0rc1-py3-none-any.whl` installed in a clean venv outside the checkout: both packs found, trace routed `change my computer DNS to 9.9.9.9` to `net.dns-change` with resolver `9.9.9.9`, no command run.
- Live Lemonade integration file: 21 passed against `http://127.0.0.1:13305` with `user.CortexZero-Gemma`.
- Live Lemonade: CPU Lemonade Server 2026.49.0, pinned llama.cpp b12633, Gemma 3 1B Instruct Q4_K_M (999,885,952 parameters), 0 backend failures.
- Routing comparison (deterministic / with Lemonade):
  - Original regression 83/97 (85.6%) / 84/97 (86.6%), false routes 1 / 1
  - Frozen difficult 22/30 (73.3%) / 21/30 (70.0%), false routes 5 / 6
  - Independent semantic 28/33 (84.8%) / 29/33 (87.9%), false routes 3 / 3
- Categories (deterministic): difficult out-of-scope 10/10, typo-heavy 10/10, ambiguous 2/10; independent out-of-scope 7/7, typo-heavy 8/8, adversarial 5/5, compositional 5/6, ambiguous 3/7.
- Structured output: 1/1 progressive call, 31/31 weighted-plus-Lemonade calls, 12/12 weighted-plus-Lemonade on each other suite.
- Baseline before the release work: 53/97, 15/30, 23/33.
- Historical archive at `bench/CPU_ROUTING_EXTENSION_RESULTS.md` remains unchanged for comparison.
- Raw evidence: `submission/amd-lemonade/evidence/cpu-comparison-0.3.0rc1.json`.
