# R18 reconciliation addendum — author-reported digests and a gate-log correction

**Dated note, added after the R18 result was published. Nothing in this note
changes a score, a decision row, a fixture file or the accepted draw.**

## Why this note exists

The two original prompt-authoring subagents finished after the R18 report had
already been written and published. Their completion reports included SHA-256
digests for the files they authored. The R17 round established the rule that an
author-reported digest is never trusted, so both reports were reconciled against
the delivered files and against the digests pinned in the frozen fixtures.

## Reconciliation

| File | Author-reported SHA-256 | Locally computed SHA-256 | Match |
|---|---|---|---|
| `dev18.json` (development draw, 40 prompts) | `ed6b05f4…` | `ed6b05f4…` | **yes** |
| `source18.json` (validation attempt 1, rejected) | `fcd216f7…` | `fcd216f7…` | **yes** |

Both digests match the delivered files byte for byte. The attempt-1 rejection
record pins `fcd216f7…`, which is the same value, so the rejected draw the gate
rejected is exactly the file the author delivered.

## Pinned fixture digests

| Fixture | Pinned source digest | Delivered copy | Match |
|---|---|---|---|
| `dev/` (40-prompt development fixture) | `ed6b05f4…` | `ed6b05f4…` | **yes** |
| `fixture/` (120-prompt validation fixture) | `795abcbb…` | `795abcbb…` | **yes** |

The accepted validation draw is `source18d.json` with digest `795abcbb…`, which
is also the digest pinned in the fixture's `hashes.json`. The development draw,
the accepted validation draw and both rejected draws are therefore all accounted
for, with locally computed digests throughout.

## Gate-log correction

The gate log contained **two identical entries for attempt 3** (`source18c.json`).
The gate was run once on that draw; the duplicate was created when the rejection
was archived in two separate steps. It is a logging artifact, not a second gate
run and not a second rejection. The duplicated entry has been removed and the
log now records one entry per attempt:

| Attempt | File | Digest prefix | Outcome |
|---|---|---|---|
| 1 | `source18.json` | `fcd216f7…` | rejected |
| 2 | `source18b.json` | `c81bb0c2…` | rejected |
| 3 | `source18c.json` | `5942e3bc…` | rejected |
| 4 | `source18d.json` | `795abcbb…` | **accepted** |

The gate outcomes, the rejected-draw archives and every score are unchanged by
this correction. The archive was rebuilt and re-verified after it: the manifest
covers every archived file, and the replay from a clean extraction reproduces
every variant's score.


---

## Second addendum — attempt-2 author report, and a self-validation discrepancy

**Dated note, added when the attempt-2 authoring subagent's completion report
arrived. Nothing changes a score, a decision row, a fixture file or the
accepted draw.**

| File | Author-reported SHA-256 | Locally computed SHA-256 | Match |
|---|---|---|---|
| `source18b.json` (validation attempt 2, rejected) | `c81bb0c2…` | `c81bb0c2…` | **yes** |

The delivered file matches the digest pinned in the attempt-2 rejection record,
and the archived rejected copy is byte-identical to the delivered file.

**A more important finding than the digest.** The attempt-2 author's completion
report asserted two things about its own file:

- "every four-word opening is unique (max share 1, zero collisions)"
- "no reused rejected/near-duplicate sentences or discouraged openings"

The gate rejected that file for **one exact normalized duplicate** — ID 101 in
the `polar` stratum, `does aa fall short of bb`, which matched a prompt already
present in the historical reference pool. The author's own validation therefore
did not catch what the gate caught.

This is not an accusation against the author. It is a demonstration of why the
gate is code rather than a request to an author: an author asked to validate its
own output against a reference pool it cannot see will reliably report success,
because it has no way to know the pool's contents. **Author self-validation is
not evidence of novelty.** The independent, locally computed gate is.

The rule adopted in R17 and applied throughout R18 — every digest computed
locally from the delivered file, every novelty claim checked by the gate, never
by the author — is the correct rule and is retained.


---

## Third addendum — attempt-3 author report

**Dated note, added when the attempt-3 authoring subagent's completion report
arrived. Nothing changes a score, a decision row, a fixture file or the
accepted draw.**

| File | Author-reported SHA-256 | Locally computed SHA-256 | Match |
|---|---|---|---|
| `source18c.json` (validation attempt 3, rejected) | `5942e3bc…` | `5942e3bc…` | **yes** |

The delivered file matches the digest pinned in the attempt-3 rejection record,
and the archived rejected copy is byte-identical to the delivered file.

**Gate outcome.** The gate rejected attempt 3 for **four exact normalized
duplicates**, including one inside the `gap` stratum which the round's
variants target, and near-duplicate overlap in the `polar` stratum above 25%.
The rejection was logged before any candidate was executed against the draw,
and the file was archived without local editing.


---

## Fifth addendum — attempt-4 author report (accepted draw)

**Dated note, added when the attempt-4 authoring subagent's completion report
arrived. Nothing changes a score, a decision row, a fixture file or the
accepted draw.**

| File | Author-reported SHA-256 | Locally computed SHA-256 | Match |
|---|---|---|---|
| `source18d.json` (validation attempt 4, **accepted**) | `795abcbb…` | `795abcbb…` | **yes** |

The delivered file matches the digest pinned in the fixture's `hashes.json`,
and the fixture's delivered copy is byte-identical to the delivered file.

**Gate outcome.** The gate accepted attempt 4 with **zero exact normalized
duplicates** against 1036 historical prompts, one near-duplicate at 0.83%
(below the 10% threshold), and two shared four-word openings (below the 5%
threshold). No stratum exceeded 40% of the draw. The acceptance was logged
before any candidate was executed against the draw, and the file was used
as the frozen validation fixture for the five-variant evaluation.

**All four R18 author delegations are now reconciled.** The accepted draw,
the three rejected draws, and the development draw are all accounted for
with locally computed digests that match the author reports.
