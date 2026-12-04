# Cortex Zero 0.3.0rc1 — final report

## Verdict

**Release candidate ready for owner review; not fully target-compliant.** The original regression
target, out-of-scope target, typo target, structured-output target and safety requirements are met.
The difficult-suite and ambiguity targets are not met. No benchmark labels, case files or expected
answers were changed, and no claim in this report rests on an unmeasured run.

## Release

- Version: `0.3.0rc1`
- Branch: `codex/cortexzero-lemonade-release`
- Commit under test: `2d776c44514677d42e5063af73b76891d3c311de`
- Raw comparison: `submission/amd-lemonade/evidence/cpu-comparison-0.3.0rc1.json`

## Architecture improvements

- Misspellings within one edit of several library terms are kept as lattice alternatives instead of
  one silent guess; a correction is recorded only when the candidate is unique.
- A single complete reading may collect its roles across clauses, so narrative reports route; two
  complete readings still cannot merge.
- Complete read-only readings are ranked by the number of distinct symbols each consumed; ties ask
  (or go to the model); one fully guarded direct action outranks a read-only reading.
- Lexicon, near-miss and exclusion data extended (>200 phrases), plus typed `semantic.hosts`.
- Action request detection accepts how-to/please phrasings while execution blockers
  (`without`, `never`, `do not`, hypotheticals) still veto.

## Benchmarks — before and after (deterministic progressive router)

| Suite | Before (026b742) | After (696fa46) | With Lemonade |
| --- | ---: | ---: | ---: |
| Original regression (97) | 53/97 (54.6%) | **83/97 (85.6%)** | 84/97 (86.6%) |
| Frozen difficult (30) | 15/30 (50.0%) | **22/30 (73.3%)** | 21/30 (70.0%) |
| Independent semantic (33) | 23/33 (69.7%) | **28/33 (84.8%)** | 29/33 (87.9%) |
| False routes (3 suites) | 11 | **9** | 10 |

Categories after: difficult OOS 10/10, typo 10/10, ambiguous 2/10; independent OOS 7/7, typo 8/8,
adversarial 5/5, compositional 5/6, ambiguous 3/7.

## Tests

- 154 passed, 11 skipped, 0 failed. Skips: the absent draft `family-camping` pack.
- Safety suite: 40/40 passed; zero queued actions or action-mode runner calls across 11 invalid
  prompts, including a following literal `yes`.
- Pack validation: 2 packs, 0 errors, 0 warnings.
- Structured model output: 1/1 progressive, 31/31 and 12/12 weighted-plus-Lemonade.

## Lemonade and hardware

- Verified live: Gemma 3 1B Instruct Q4_K_M (`ggml-org/gemma-3-1b-it-GGUF`, SHA-256 pinned),
  Lemonade Server 2026.49.0, llama.cpp b12633, CPU backend on AMD Ryzen AI 7 350.
- Archived: the same file on the Radeon 860M through Vulkan (27/27 layers offloaded) and a real
  model-load failure/recovery.
- LFM2.5-1.2B and Llama 3.2 1B (stock and fine-tuned) exist locally only as truncated partial
  files, so their headers are inventoried but **no live completion is claimed** for them.
- ROCm could not be tested: `/dev/kfd` was not accessible to the account.

## Safety

Command allowlist, argv-only execution, slot validation, action consent on the next turn only,
verification steps, timeouts and evidence logging are unchanged. The new direct-request and
execution-blocker rules were added inside the existing action gate; the 40-test safety suite and the
adversarial cases pass.

## Document ingestion

UTF-8 ingestion with source SHA-256 and line spans, plus an optional Tesseract PNG OCR adapter
(pixel bounding boxes, 8 MiB / 16 Mpx caps, 10 s timeout). The OCR smoke matched 7/7 words with
provenance. Ingestion does not feed routing; review artifacts are separate.

## Compute

$0 additional paid compute. Local CPU inference only.

## Remaining limitations

1. **Ambiguity recognition: 5/17 (29%).** The parser routes some underspecified prompts to a
   plausible read-only branch instead of asking. A blunt "two topics means ask" rule cost ~20
   correct legacy routes for ~2 wins and was rejected on evidence.
2. **Difficult suite: 73.3%** (target 80%). Almost entirely the ambiguity category.
3. The model gate fires only when two or more validated readings survive, so the 1B router is
   consulted rarely and cannot repair a single over-confident reading.
4. Target-device extraction is 9/16 on the annotated independent set.
5. Live verification covers Gemma only; other 1B checkpoints are header-inventoried.

## AMD submission readiness

Code, packs, tests, traces, raw evidence, install instructions, licensing inventory, demonstration
and description are in `submission/amd-lemonade/`. The external application has **not** been
submitted and `main` has **not** been merged; both are owner actions.

## Deliverables

```
submission/amd-lemonade/README.md          entry point
submission/amd-lemonade/ARCHITECTURE.md    progressive router + 0.3.0rc1 rules
submission/amd-lemonade/RESULTS.md         measured comparison + acceptance table
submission/amd-lemonade/INSTALL.md         clean install
submission/amd-lemonade/LEMONADE.md        real backend setup + evidence
submission/amd-lemonade/SAFETY_REVIEW.md   action-boundary review
submission/amd-lemonade/INGESTION.md       text and OCR ingestion
submission/amd-lemonade/INVENTORY.md       dependencies and licences
submission/amd-lemonade/DEMO.md            demonstration workflow
submission/amd-lemonade/SUBMISSION.md      challenge description
submission/amd-lemonade/evidence/          raw runs
.cortex-mission/                           ledger, decisions, errors, tests, handoff
```
