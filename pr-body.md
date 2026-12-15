Three repairs, a novelty gate that rejected two draws before scoring, and a result that shows how narrow the grammar really is.

**Repairs** (each a separate commit with tests, developed on R16 as development data):

- **R17A vocabulary** (`b909d01`): admit ordinary request verbs, modifiers and comparison synonyms as classes rather than one word at a time, and generalise the plural-output rule so a plural noun with any modifier ("their complete readings", "which values correspond to each") is a request for both readings rather than a silently dropped field.
- **R17B inverted entity choice** (`058a28d`): match the candidate pair and the comparison phrase together, so "Is it North or South that has the smaller value?" is answered like "Is it North or South that is lower?".

**The novelty gate.** The protocol fixed the rule before any prompt existed: reject when more than 4 exact normalized repeats exist, or when any exact repeat falls in a stratum a repair targets. Two draws were rejected before scoring — attempt 1 for a repeat in the inverted stratum, attempt 2 for a repeat in the smaller stratum plus three others — and both are archived with digests and reasons. The third draw passed with one repeat in a non-targeted stratum. No contaminated draw was ever scored. One author-reported digest did not match the delivered file; the locally computed digest is authoritative and is the one pinned everywhere.

**Results on the fresh-only subset (47 prompts) — the primary blind evidence:**

| Stage | Correct | Complete | Unsafe | Gate |
|---|---:|---:|---:|---|
| baseline `659ba3b` | 23 | **8/32** | **1** | fail |
| + vocabulary | 25 | **10/32** | **0** | fail |
| + inverted | 25 | **10/32** | 0 | fail |
| **repaired** | **25** | **10/32** | **0** | fail |

**Coverage collapsed to 31% and the candidate still fails the gate.** The safety property held: the one unsafe answer is gone and every required clarification was honoured. But the R16 draw scored 20 of 25 complete for the same policy family. Forcing novelty changed the author's register — R16 prompts began with "What", "Which", "Tell"; R17 prompts begin with "Determine", "Estimate", "Assess", "Ascertain", "Establish", "Judge" — and the grammar turned out to be fitted to the earlier draws' register without anyone noticing. Rule-level attribution: 15 misses are unknown vocabulary, 2 name the output and the two records but match no plural-request construction, 1 is a lower request without a name noun, 1 is a weak gap word correctly held for review.

Both repairs worked on the prompts they were built for — the R16 suite now reaches 32/32 complete with zero unsafe answers — and neither solved the underlying problem. A closed vocabulary fitted to one register does not generalise; five rounds of evidence now say it cannot be enumerated.

**Next:** not more vocabulary words. Either the grammar widens along a generative rule that covers whole classes of request construction, or an unfamiliar request is recognised as unfamiliar and routed to a mechanism that is not a fixed word list.

**Regression:** R13 and R13G unchanged with zero new unsafe answers; R16 improved to 32/32 complete with zero unsafe answers.

Independent scorer sharing no code with the study scorer reproduces every number; all four stages repeated byte-identically; the archive replays from a clean extraction and rebuilds the four policy stages from git. A reconciler proves both rejected draws are archived, never scored, and differ from the accepted draw. Engine suite 232 passed, 9 skipped. Vault manifests identical across 450 files. Offline only: no model client, no live service, no inference, no approvals granted.

Research only. No production dispatch, no production approval, no change to the vault or the user's Hermes configuration.
