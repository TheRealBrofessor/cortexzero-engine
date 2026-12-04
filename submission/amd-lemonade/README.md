# Cortex Zero — AMD Lemonade release candidate

**More capability. Same model.** A deterministic semantic parser does the work; a 1B model running
through Lemonade decides only between validated read-only readings.

Release version `0.3.0rc1`. The measured comparison and acceptance table are in
[RESULTS.md](RESULTS.md).

| Document | What it covers |
| --- | --- |
| [RESULTS.md](RESULTS.md) | Before/after benchmarks, categories, latency, acceptance targets, reproduce command |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Progressive routing, 0.3.0rc1 selection rules, pack schema, trust boundaries |
| [INSTALL.md](INSTALL.md) | Clean install and wheel check |
| [LEMONADE.md](LEMONADE.md) | Real Lemonade Server setup, pinned checkpoint, CPU/Vulkan evidence |
| [SAFETY_REVIEW.md](SAFETY_REVIEW.md) | Action consent boundary and adversarial retest |
| [INGESTION.md](INGESTION.md) | UTF-8 ingestion and optional Tesseract PNG OCR |
| [INVENTORY.md](INVENTORY.md) | Dependencies, model licences, commercial-use notes |
| [DEMO.md](DEMO.md) | Five-minute demonstration workflow |
| [SUBMISSION.md](SUBMISSION.md) | Draft challenge description for owner review |
| [evidence/](evidence/) | Raw comparison JSON, loader logs, model recovery, OCR artifact |

## Headline numbers (deterministic progressive router)

- Original regression: **83/97 (85.6%)**, 1 false route
- Frozen difficult: **22/30 (73.3%)**, 5 false routes — target 80% **missed**
- Independent semantic: **28/33 (84.8%)**, 3 false routes
- Out-of-scope: **17/17**; typo-heavy: **18/18**; ambiguity: **5/17** — target 90% **missed**
- Live Gemma 3 1B on AMD CPU: 0 backend failures, structured replies valid

## Quick start

```sh
cd cortexzero-engine
python3 -m venv .venv && .venv/bin/pip install -e .
.venv/bin/cz pack validate
.venv/bin/cz trace 'change my computer DNS to 9.9.9.9'
.venv/bin/python -m pytest -q
```

The engine's command steps target Linux (NetworkManager/systemd). Answer-only packs run anywhere.
