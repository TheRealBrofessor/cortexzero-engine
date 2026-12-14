Three repairs and a blind validation whose draw failed its own novelty test.

**Repairs** (each a separate commit with tests, developed on R15 as development data):

- **R16A safety** (`713077a`): refuse any request that leaves the choice of output to the assistant, whatever wording carries it — "which do you want?", "would you rather", "whichever you prefer", "you choose", "you pick", "either". An entity choice between the two sites is untouched.
- **R16B coverage** (`31a4f8c`): treat an inverted entity choice ("Is it North or South that is lower?") as a request for the lower site name, while every genuine yes/no proposition stays out of scope.
- **R16C coverage** (`659ba3b`): allow a comparison phrase ("lower than South") when the request also names an unsigned difference and asks for no signed quantity.

**The draw failed the novelty check, and that is the round's main finding.** Ten of the 48 prompts are exact normalized repeats of earlier prompts; eight come from R15, the very set the repairs were developed against, and M45 is byte-for-byte the prompt R16B was built from. The author reached for the shortest way to express an output choice ("gap or values?"), which is exactly the wording earlier prompts already used. Prompt-level novelty has to be checked, not assumed.

**Results on the fresh-only subset (38 prompts) — the primary blind evidence:**

| Stage | Correct | Complete | Unsafe | Gate |
|---|---:|---:|---:|---|
| baseline `1d66632` | 32 | 20/25 | **1** | fail |
| + safety | 33 | 20/25 | **0** | fail |
| + coverage | 33 | 20/25 | 0 | fail |
| **repaired** | **33** | **20/25** | **0** | fail |

The safety repair generalises: M32 "Between gap and smaller, you pick for North and South." went from a wrong answer to a correct clarification, taking fresh unsafe answers from one to zero. The coverage repairs cannot be shown to generalise — their target prompts were repeats, and the one genuinely fresh inverted prompt (M47) is still refused because the repair matches the pair form but not the full inverted phrase. Their fresh-language benefit is unproven, not disproven.

Five answerable prompts remain refused on fresh language, and all five are now vocabulary gaps or an over-narrow pattern, not safety failures: "correspond", "complete", "minimal" and "know" are ordinary words the closed grammar does not know, and the inverted pattern does not generalise. The repaired policy still fails the gate on coverage (20/25 = 80% against 90%) having fixed safety.

**Regression:** R13, R13G and R14 unchanged with zero new unsafe answers; R15 improved to 31/32 complete with zero unsafe and now passes its gate for the first time.

Independent scorer sharing no code with the study scorer reproduces every number; all four stages repeated byte-identically; the archive replays from a clean extraction and rebuilds the four policy stages from git. A provenance script traces every exact repeat back to the suite it came from. Engine suite 223 passed, 9 skipped. Vault manifests identical across 450 files. Offline only: no model client, no live service, no inference, no approvals granted.

Research only. No production dispatch, no production approval, no change to the vault or the user's Hermes configuration.
