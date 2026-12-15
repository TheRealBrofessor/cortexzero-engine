# R18 novelty: reference pool, checks, thresholds and every rejection

## Why this round has a gate at all

Rounds 16 and 17 both produced draws whose novelty was weaker than intended. R16 had ten exact normalized repeats; R17's gate rejected two draws before a third passed. A score computed on a draw that repeats development prompts measures memorisation, not generalisation, and the R17 result — 10 of 32 complete on a fresh draw against 20 of 25 on an older one — was a coverage collapse that would have been invisible without a draw the gate let through.

R18 therefore applies the gate **before any candidate is executed against a draw**, and the gate is code, not a reading of the prompts.

## Reference pool

`bench/novelty18.py` builds the pool from every historical prompt in the study directory: R5 through R17 draws, both R13 contrast sets, the demonstration prompts, the router training phrases, every literal prompt embedded in the engine unit tests, every previously **rejected** validation draw, and all known contrast and paraphrase examples.

A curated pool is generated at `refs/reference_pool18.json` and is authoritative when present. It was built by a single script that walks every JSON and Python file in `/home/bighomie/cz-ssd-study`, extracts every string that carries a request, and normalises it. **1036 distinct normalised historical prompts** were collected for the R18 draws.

Normalisation replaces the two site names with role tokens (`north`/`south` -> `aa`/`bb`) and keeps everything else, so a prompt is "the same" only when its wording is the same once the entities are abstracted.

## The six checks

| # | Check | Threshold | Rationale |
|---|---|---|---|
| 1 | exact normalised duplicate of any reference prompt | **0** in the primary draw | An exact repeat can only inflate a score. Zero is the only defensible limit for the primary draw. |
| 2 | exact duplicate inside a stratum the variants target | **0** | A repeat in a targeted stratum (gap, smaller, smaller-gap) is exactly the case a repair was built for; it cannot be evidence. |
| 3 | near-duplicate, normalised similarity >= 0.90 | <= **10%** of the draw | The domain is narrow, so some lexical overlap is unavoidable. A tenth of the draw may echo history. |
| 4 | shared normalised four-word opening | <= **5%** of distinct openings | Catches register reuse, which the R17 draw demonstrated in a register shift of 23 new leading words. |
| 5 | exact or near-duplicate overlap inside one stratum | <= **25%** | A stratum that is mostly history is not a stratum. |
| 6 | any stratum's share of the draw | <= **40%** | Catches a draw concentrated on one easy construction. Applied only to draws of 40 or more. |

Why these thresholds distinguish undesirable repetition from unavoidable overlap: the domain has three outputs and two records, so lexical variety is bounded. Every request must name the two sites, and many requests must contain a word from the output vocabulary. Setting every limit to zero would make the task unwritable; setting them loosely would make the gate decorative. The chosen values admit genuine lexical variation while failing a draw that reuses a construction.

## Every rejection

| Attempt | File | Outcome | Reason |
|---|---|---|---|
| 1 | `source18.json` | **rejected** | 9 exact normalized duplicates, 3 of them in targeted strata |
| 2 | `source18b.json` | **rejected** | 1 exact normalized duplicate (ID 101, `polar` stratum) |

Both rejections happened **before any candidate was executed against the draw**. Neither was repaired locally. Each was archived under `rejected/` with its digest and reason, and sent back to the author with the offending construction named so the author could reword it.

The first rejection is instructive: the author wrote "gap or values?" and "Do you want the gap or the values?" — the shortest possible way to express an output choice, and the wording the R13G-era prompts already used. Prompt-level novelty has to be checked, not assumed.

## What the gate cannot do

It measures lexical overlap. It cannot detect a prompt that is lexically new but semantically trivial, and it cannot detect a prompt whose *label* is wrong. Those are handled by the independent author writing each label with a rationale, by the SQL oracle generating the numeric expectations, and by reporting every ambiguous label rather than silently keeping it.
