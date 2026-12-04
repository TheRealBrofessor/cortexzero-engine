# Cortex Zero release ledger — 0.3.0rc1

| Workstream | Status | Evidence |
| --- | --- | --- |
| Branch and baseline | Done | `codex/cortexzero-lemonade-release` from `72b7204`; baseline rerun 53/97, 15/30, 23/33. |
| Spelling resilience | Done | One-edit alternatives instead of a single guess; corrections recorded only when unique. |
| Clause correlation | Done | A single complete reading may span clauses; competing complete readings still ask. |
| Reading selection | Done | Highest evidence count wins; ties go to the model or a clarification; one direct action outranks a read-only reading. |
| Intent and scope data | Done | Expanded lexicon, near-miss nouns, typed host aliases, per-branch exclusions. |
| Lemonade inference | Done | Live Gemma 3 1B Q4_K_M on CPU, 1 progressive call per suite, 0 backend failures. |
| Safety | Done | 154 tests pass, 11 skipped (draft camping pack); zero queued actions across the invalid-request suite. |
| Benchmarks | Done | 83/97 · 22/30 · 28/33 deterministic; 84/97 · 21/30 · 29/33 with Lemonade. |
| Release docs | Done | README, ARCHITECTURE, RESULTS, SAFETY_REVIEW, INVENTORY, LEMONADE, DEMO, SUBMISSION. |
| Remaining gap | Open | Ambiguity recognition 5/17 (target 90%) and difficult suite 73.3% (target 80%). |
