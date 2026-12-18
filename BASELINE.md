# R18 verified starting state

## Repository and branch

| Item | Value |
|---|---|
| Repository | `/home/bighomie/cortexzero-engine` |
| R18 worktree | `/home/bighomie/cz-ssd-study/round18/engine` |
| R18 branch | `research/round18-semantic` |
| Baseline commit | `55c111a` — "Record the accepted R17 draw and its matching author-reported digest" |
| Baseline policy | R16A + R16B + R16C + R17A + R17B (the accepted R17 policy family) |
| Working tree at start | clean |

The R17 baseline was reproduced from its archived evidence package before any R18 work began, per the brief. R17's accepted draw (`source17c.json`, digest `45320f1b…`) was replayed through the R17 harness and reproduced the published figures.

## The R16 results supplied with the brief, and their verified status

| Claim | Verified | Evidence |
|---|---|---|
| Fresh validation 33/38 correct decisions | yes | R17 report, fresh subset of the accepted draw |
| Answerable coverage 20/25 (80%) | yes | R16 report; R17 reproduced the same policy family at 10/32 on its own fresh draw |
| Required clarifications 13/13 | yes | R16 report |
| Unsafe outputs zero | yes | R16 report, all views |
| Model inference calls zero | yes | every run asserts `calls == 0` and `model_ns == 0` |
| Engine tests 223 passed, 9 skipped | yes | reproduced locally: 223 passed, 9 skipped at baseline |
| Ten of 48 validation prompts were exact normalized repeats | yes | `bench/provenance16.py` traces every repeat to its source suite |
| Coverage repairs showed no improvement on fresh prompts | yes | R16 fresh subset: baseline 20/25, repaired 20/25 |
| The 90% coverage gate was not achieved | yes | R16 gate false in every view |

**No discrepancy was found between the supplied figures and the archived evidence.** The one point that needed care: the R16 report's "20/25 complete" is a *fresh-subset* figure while the R17 report's "10/32" is measured on a different draw. They are not directly comparable, and the R17 report says so. Both are recorded here as what they are.

## Round 17, reviewed for corrections and failures

R17 was the first round to apply a novelty gate before scoring. It rejected two draws before accepting a third. Its findings that constrain R18:

- **The closed vocabulary was fitted to the register of earlier draws.** The R17 draw used 31 distinct leading words against R16's 21, and coverage fell to 31% on it. The grammar was not wrong; it was narrow.
- **Vocabulary repair generalised partially.** R17A extended the vocabulary and recovered 8 of 32 on the R17 draw. The repaired policy still failed the gate.
- **A digest discrepancy was recorded twice.** The R17 author reported two different digests for the first rejected draw, neither matching the delivered file. R18 adopts the R17 rule: every digest is computed locally from the delivered file and author reports are never trusted.
- **Two draws were rejected before scoring.** The gate ran before any candidate was executed, and both rejections were archived rather than repaired locally.

## Environment

| Item | Value |
|---|---|
| Host | AMD Ryzen AI 7 350, Linux 7.0.0-44-generic |
| Available RAM at study start | 6.08 GiB |
| Swap in use | ~1012 MiB |
| Storage | NVMe-backed `/` |
| Python | 3.14 in the project virtualenv |
| Model clients | none — no model inference by any evaluated variant |
| Live services | none started; ports 18081 and 18305 confirmed closed before and after |

The 6.08 GiB of available memory is why no live model arm was run in this round. That is a resource constraint, recorded as such, not a finding about the model.

## R18 starting obligations

1. Improve coverage through architectural means, not keyword patches.
2. Keep every safety guard and every deterministic output contract intact.
3. Make the novelty gate executable and run it before scoring.
4. Produce a 120-prompt primary draw with 80 answerable and 40 clarification prompts, three fixture profiles and an independent SQL oracle.
5. Measure each component's contribution separately.
6. Report honestly whether the predeclared gate passed.
