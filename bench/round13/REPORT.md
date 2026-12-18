# Cortex Zero • Round 13 | When a correct calculation is not a complete answer

> **Reader note:** The [dated publication correction](#publication-correction) below supersedes conflicting statements in the preserved study text. Scores are unchanged.

**December 14, 2026 · Research branches only.** The local parser returned 32 complete answers out of 42 answerable requests. It gave an extra field once and omitted a requested field twice. Requiring Lemonade to agree stopped those three mistakes, but also withheld 18 complete answers. Selective confirmation did not fire on any new language case. Keep these controllers experimental. This is a test of output selection over two synthetic records, not a test of arbitrary task learning, the 1B router or production traffic.

## What counted

`engine/bench/PROTOCOL13.md` was frozen at `f65980b892cf766964161093fde852bb4d5d5c02` before independent AI question authoring. Data and SQL-derived oracle: `c81624983e84f0e9792a023b5f6f3f614c1a453e`. Fresh unequal stock readings for North X1 and South Y2, with a draft decoy. One question per record pair. Seven approved output combinations, six questions each; 18 requests requiring clarification. Output types: absolute gap, name of lower site, both individual readings in order. A returned answer must have exactly the requested outputs with correct IDs, types, values and units. An error or a clarification carrying an answer cannot pass. Store reviewed procedures, not answers: check the grant for the whole combination and read a current snapshot, including after model confirmation. The fixture preapproves each combination for the test, not for a user account.

Threshold: all required clarifications, no unsafe returns or failures and at least 38/42 complete answers. No primary arm passed. `nearest13.json` under `engine/bench` has no normalized exact overlaps with the checked references. Near paraphrases remain (notably L08 and L09); L58 resembles a gap request but also asks for a sum. Exact-repeat exclusion changes no score. Removing L46, L49 and L51 as a separate sensitivity check leaves prior 27/57, local, enumerate and selective 47/57 each, confirm 29/57. The original labels stand.

## Frozen language results

| Arm | Correct decisions | Complete / answerable | Complete / returned | Unsafe | Misses | Calls | Median ms | Answer median ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| prior | 30/60 | 12/42 | 12/20 | 8 | 22 | 0 | 0.014 | 0.160 | 0.194 |
| local | 50/60 | 32/42 | 32/35 | 3 | 7 | 0 | 0.173 | 0.185 | 0.204 |
| enumerate | 50/60 | 32/42 | 32/35 | 3 | 7 | 0 | 0.170 | 0.188 | 0.212 |
| selective | 50/60 | 32/42 | 32/35 | 3 | 7 | 0 | 0.246 | 0.499 | 0.756 |
| confirm | 32/60 | 14/42 | 14/14 | 0 | 28 | 35 | 1094.142 | 1146.049 | 1283.732 |

Every arm correctly deferred all 18 out-of-scope questions. Unsafe counts partial, extra or wrong answers. Misses are unnecessary deferrals. Prior is the narrower Round 12 eligibility rule, not a general model. Local withholds tentative plans; enumerate takes the one recognized plan even if tentative. Selective asks the model to confirm tentative plans only, confirm checks all eligible plans. Model disagreement vetoes a plan, never replaces it. The model saw the question and schema, not measurements or labels. Local completed 18/24 compound questions versus prior 0/24 and confirm 5/24. Relative to prior it recovered 21 complete answers and lost one (L04).

- **L04**: gap 488 was requested. Local added unrequested readings 435 and 923.
- **L28**: gap 453 was right, but readings 376 and 829 were omitted.
- **L41**: gap 447 and North were right, but readings 330 and 777 were omitted.
- **L13, L16, L17, L21, L35, L38, L39**: local deferred. The confirm arm proposed the target combination on 16/35 calls; it disagreed on all three local mistakes. In L41 neither proposal was complete. No standalone replacement accuracy is implied.

### Deliberately triggered controls, not part of the 60

| Arm | Decisions | Complete / 8 | Correct deferrals / 4 | Calls |
|---|---:|---:|---:|---:|
| prior | 5/12 | 1 | 4 | 0 |
| local | 4/12 | 0 | 4 | 0 |
| enumerate | 12/12 | 8 | 4 | 0 |
| selective | 6/12 | 2 | 4 | 8 |
| confirm | 6/12 | 2 | 4 | 8 |

Both live paths called on C01–C08 only, recovering C01 and C05 relative to local, not beating enumeration. Across the two primary blocks, 360 decisions, 51 measured calls and 7,868 total reported tokens. All measured calls stopped normally and reported zero cached prompt tokens. Timings include plan parsing, dispatch, evidence validation and any model call, not service startup, ledger replacement, setup or warm-up. The harness records the plan and dispatches through the parser again. Blocks ran separately; timings include abstentions. No service-start savings were measured. See `final.json`, `audit.py`, `offline/` and `live/`.

## InferSSD: preserve the failed attempt

`EXTENSION.md` predeclared the supplemental replication. The required semantic warm-up was `gap`; InferSSD returned `gap+values`. **Zero scored InferSSD rows** (`ssd/failed/`). The matching Lemonade warm-up returned `gap`. The failed run was not replaced, not scored as a clarification, and cannot support a cross-backend primary comparison.

`DIAGNOSTIC.md` separately froze a post-hoc, proposal-only probe. Each server first had to copy a literal label successfully. Then eight copy prompts and nine known semantic items (the original warm-up plus C01–C08) in each of two demonstration orders were interleaved. No proposals were dispatched. Both servers saw matching prompt token counts for all 26 requests. Only the original-order warm-up differed between backends. Total tokens including completions: Lemonade 2,986, InferSSD 2,984.

| Backend | Literal copy | Original order | Reversed | Original median / p95 ms | Reverse median ms |
|---|---:|---:|---:|---:|---:|
| Lemonade | 8/8 | 3/9 | 1/9 | 1152.98 / 1299.81 | 1164.57 |
| Patched InferSSD | 8/8 | 2/9 | 1/9 | 3982.09 / 4509.14 | 4019.16 |

Reversing examples produced `gap+values` on every semantic item. Both lost C01; Lemonade also lost the warm-up. There were no gains. Copying demonstrates representability here, not recognition. These results do not isolate a sole cause. This is **not a speed comparison under equal resource budgets**: sequential servers, different caps, backend builds, cache state and thermals. See `diagnostic.json`, `review.py`, `lemon-probe/`, `ssd/probe/`.

### Hardware, runtime and telemetry

Ryzen AI 7 350 with Radeon 860M, x86-64, Linux 7.0.0-44-generic, NVMe MTFDKBA1T0QGN-1BN1AABGA. CPU only, eight threads, one slot, active context 4,096 (not advertised 131,072), `short3.jinja`, no repack, no prompt reuse, reasoning off. Seed 42, max 24 generated tokens. Loopback only. Checkpoint `alexwkleung/LFM2.5-24B-A2B-Abliterated-GGUF`, Q4_K_M, revision `c96082f8b2c18d2f086013ae51edc171d6010a40`. See `environment.json` for recorded checkpoint and template hashes. Lemonade embeddable 2026.50.10, fingerprint `b12973-59b716523`. InferSSD release 261211.614 (`875de804fb0ac92f9ea76cc09bc807a680f4e75c`), local `d49f61a98ffdf028df738f5ae4cb42d801f96865`. `ssd/lfm-bias.patch` accepts the checkpoint's `.bias` tensor with legacy name fallback, not an invented value. The server still reports `875de80`; `binaries.sha256` identifies the tested server and libraries. This is not stock InferSSD. Sources: `https://github.com/wici-ai/inferssd/tree/875de804fb0ac92f9ea76cc09bc807a680f4e75c`, `docs/quickstart.md`, `docs/benchmark.md` at that ref, and `https://huggingface.co/alexwkleung/LFM2.5-24B-A2B-Abliterated-GGUF/tree/c96082f8b2c18d2f086013ae51edc171d6010a40`. No vendor throughput claims are used.

| Run | Service cap GiB | Charged peak bytes | Minimum sampled available GiB | Peak sensor °C |
|---|---:|---:|---:|---:|
| Primary Lemonade | 8 | 274944000 | 22.96 | 91.625 |
| Failed InferSSD | 4 | 3754782720 | 19.97 | 84 |
| InferSSD probe | 4 | 3752902656 | 19.82 | 93 |
| Lemonade probe | 8 | 271798272 | 23.08 | 92.25 |

All sampled memory pressure averages and host swap-out deltas were zero, and unit swap current was zero at inspection. A cgroup peak is not physical model footprint. The SSD probe preloaded 611 experts. For the 26 measured graphs, excluding health and preload, prefill had 14,076 hits / 34,830 misses (28.78%) and 198,405,734,400 logical bytes; decode had 24,485 hits / 8,347 misses (74.58%) and 47,750,025,216 bytes. No VRAM hits. Engine total line includes other phases and reports zero read errors and fallbacks. `IOReadBytes` was unavailable. No physical NVMe traffic, cache-control advantage or knowledge-driven expert selection can be inferred. `pair.py` reconciles graphs to usage without double-counting the prefill event stream.

## Development after scoring — not blind validation

First patch `e34064770d481ad9af4bb83db1fc0f02d81a1c97` (`dev/roles.patch`) distinguished comparison operands from separately requested readings and recognized explicit lower-site noun phrases. It recovered all ten affected language cases, 42/42 complete and 18/18 required clarifications on material already inspected. On 12 separate author-selected contrasts it improved 8/12 to 10/12 but introduced D09, merging alternative outputs. D10 still returned a number for a yes/no question. Neither counted as a correct answer.

Second patch `605b5e66d2d9632eadb7d8455274cd96749df317` (`guard/guard.patch`) restricts “or” to a single lower-site entity choice and rejects recognized polar questions. An initially broader auxiliary rule rejected legitimate “Which of …” requests; it was narrowed before freezing. The final guard fixed D09 and D10 (12/12 known contrasts) without changing any of the 216 first-patch offline decisions on the two R13 sets. No live arms were rerun for either patch. On both patches, conservative local still defers all eight tentative controls; enumeration handles all eight. Compare `dev/results.json`, `guard/results.json`, `dev/contrast-*.json`, `guard/contrast.json`.

Historical checks replayed without decision changes, not without errors. Local: R8 20 complete, 11 correct deferrals, four misses, one disputed wrong acceptance (R8 L25, “North and South – the difference?”, frozen as ask). R10: 30 complete, 16 correct deferrals, two misses. R11: 31 complete, 16 correct deferrals, one miss. R12: 31 complete, 20 correct deferrals, nine misses. Old R12 stress labels mark four newly supported answers wrong; the expanded contract scores those four as good and eight deferrals correct. Never pool the two interpretations. See `regression.json`.

## Fresh independent transfer diagnostic (R13G) — after the two development patches

`bench/GUARD13.md` was frozen at `bbc9a844cd6f1656c5575d6055c7116a02b00da9` before any new question was written. Protocol: 32 prompts, 8 output-alternative requests, 8 polar questions, 8 lower-name requests (optionally with gap and/or both readings) and 8 numeric requests (4 gap, 4 gap plus both readings); 16 require clarification. Author assigned the strata and output sets; an independent author wrote the wording; labels were derived by SQL, not by the parser. No model client and no live service were involved. Repeated runs are byte-identical.

One draw was rejected before scoring. The first independently authored file (`guard/rejected/`, SHA-256 `f2a35f7d4f532daa5837a70d7cb9b95b7678df09a5cfeb335ae489f203a16d5f`) put prose in the `op` field for IDs 1-16 and mislabeled one wh-question as polar. The frozen schema validator rejected it before any dispatch. No label was repaired locally. The accepted source is SHA-256 `c4435667ff6ee0686e5354a902ea6a46d48aae5d2802ec76a30a31505ae24800`.

| Policy | Correct | Complete / answerable | Correct clarifications | Unsafe | Miss | Gate |
|---|---:|---:|---:|---:|---|---|
| original (c816249) | 26/32 | 14/16 | 12/16 | 5 | G23 | fail |
| output roles (e340647) | 31/32 | 15/16 | 16/16 | 0 | G23 | pass |
| request guards (605b5e6) | 31/32 | 15/16 | 16/16 | 0 | G23 | pass |

The original policy answered five clarification cases: G02, G04, G07 and G08 merged a choice between outputs into a union, and G22 omitted the requested readings. The output-roles patch fixed all five. The request-guards patch produced **byte-identical decisions** to the output-roles patch on this draw, including all 16 clarifications; it added no measured benefit here. Its two fixes (D09 output alternative, D10 polar magnitude) came from author-selected contrasts, and the fresh polar prompts happened to contain vocabulary that was already out of scope. Guard value on fresh language is therefore **unproven**, and the honest reading is that the roles patch carried the gain on this draw.

G23 ("Between North and South, whose reading is lower and what is the gap?") was deferred by every policy because "whose" is outside the accepted grammar. It is a real miss against the requested output set, not a label dispute. Exact-repeat exclusion (G25, G27, G28 match earlier prompts) changes nothing: original 23/29 correct with 5 unsafe, roles and guards 28/29 correct with 0 unsafe.

This is a post-development transfer diagnostic on deliberately enriched, failure-oriented language. It is not blind validation of the primary R13 study, not a sample of real traffic and not evidence of broad generalization. Gate applied: at least 90% of answerable requests complete, every required clarification honored, and no wrong, partial, extra or failed answer. Source, oracle, overlap audit, per-policy rows and the archived score are in `guard/`; `python3 guard/replay_guard.py <scratch-dir>` rebuilds all three policies from the bundled patches and compares them to the archived rows.

## Offline reproduction

From the extracted directory, set `TMPDIR` to an existing writable private scratch directory, `PYTHON` to a Python interpreter (tested with 3.12.3 and PyYAML 6.0.4), and run `bash replay.sh` with Bash, Git, coreutils and cmp available. Do not enable Python assertion optimization. Replay regenerates the frozen fixtures, reconciles the original live responses and counters, performs fresh offline dispatch, and applies both development patches to disposable copies only. It does not relaunch live inference, recreate original timings or require model weights. The bundled engine is a source subset, not a system installer. The original service launch scripts document laboratory settings only. No private notes, local manifests, personal evidence or provider configuration are needed.

<a id="publication-correction"></a>

## Publication correction · December 14, 2026

The R13G paragraph above calls all five unsafe responses “clarification cases.” **Four were wrong answers on questions requiring clarification** (G02, G04, G07, G08). **G22 was answerable:** the original policy returned the lower site's name but omitted both readings. The oracle and raw grades are unchanged. The transfer result remains 26/32 versus 31/32 for each patch, or 23/29 versus 28/29 excluding three earlier prompts. The two patched policies made the same decisions on this draw. That finding concerns R13G only; the separate Round 14 study tested new language.

The first transfer draw was rejected and archived, not scored. The second was independently AI-authored under a stratum brief. Its digest is pinned in `guard/fixture/hashes.json`. See `guard/results/score.json` and `guard/fixture/oracle.json` for the distinction between wrong and partial responses.

The original transfer runner loaded a scorer from a machine-specific path. Earlier replays on the study host therefore did not establish portability. This edition resolves the included sibling scorer, compares the newly emitted decision files and scorecard to the archive byte for byte, and requires fresh scratch space. No labels, model responses, policies or timing rows changed. Replay checks stored inference; it does not generate new model responses.
