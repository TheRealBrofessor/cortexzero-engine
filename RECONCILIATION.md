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
