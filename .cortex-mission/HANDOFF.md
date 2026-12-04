# Engineering handoff — 0.3.0rc1

## Resume point

Repository `/home/bighomie/cortexzero-engine`, branch `codex/cortexzero-lemonade-release`.
The measured code revision is `696fa46ff8823c57364db81770c86e01e4e122e7`; later commits on the branch are documentation only. Use `git log` for the current head. Read
`TASK_LEDGER.md`, `DECISIONS.md`, `TEST_RESULTS.md` and `FINAL_REPORT.md` before continuing.

## What changed in this pass

`czengine/semantic.py` (selection rules) and `packs/home-network` (lexicon/data) were revised, with
regression tests in `tests/test_semantic.py`. The summary is in `DECISIONS.md` and
`../submission/amd-lemonade/ARCHITECTURE.md`.

Deterministic progressive routing: 83/97 regression (85.6%, 1 false route), 22/30 difficult
(73.3%, 5 false), 28/33 independent (84.8%, 3 false). With the live Gemma gate: 84/97, 21/30, 29/33.
OOS 17/17, typo 18/18, structured 1/1 progressive, safety 40/40.

## Open work, in priority order

1. Ambiguity recognition is 5/17 (target 90%). The ten difficult `ambiguous` cases are the gap. A
   topic-count gate was measured and rejected (cost ~20 legacy routes). The next honest lever is a
   learned ambiguity signal or a model gate that can fire on a single complete reading, evaluated on
   dev sets only.
2. Target-device extraction is 9/16 annotated. The remaining errors are clause attribution around
   `on my <device>` when several devices appear in one narrative.
3. Live verification covers Gemma 3 1B only. LFM2.5 and Llama 3.2 1B files in
   `/tmp/cz-lemonade-runtime` are truncated partials (11–42 MB, not full weights); do not claim live
   completions without a full download and a pinned digest.
4. Port-listening without a port asks for a port instead of listing all ports. A `requires`/`unless`
   step guard would fix it; it needs handler, schema and test changes.

## Verify

```sh
cd /home/bighomie/cortexzero-engine
.venv/bin/python -m pytest -q                 # 154 passed, 11 skipped
.venv/bin/cz pack validate                    # 0 errors, 0 warnings
curl -fsS http://127.0.0.1:13305/v1/health
.venv/bin/python bench/compare_release.py bench/cases-dev4.yaml \
  bench/cases-cpu-routing-v1.yaml bench/cases-semantic-frozen-v1.yaml \
  --out /tmp/cz.json --revision "$(git rev-parse HEAD)" \
  --model user.CortexZero-Gemma --checkpoint ggml-org/gemma-3-1b-it-GGUF:Q4_K_M \
  --gguf-sha256 8ccc5cd1f1b3602548715ae25a66ed73fd5dc68a210412eea643eb20eb75a135 \
  --parameter-count 999885952 --server-pid <llama-server pid>
```

The Lemonade daemon on `127.0.0.1:13305` uses `/tmp/cz-lemonade-runtime` with the Gemma file already
downloaded. `--server-pid` takes the `llama-server` child PID (from `/v1/health`), not `lemond`.
