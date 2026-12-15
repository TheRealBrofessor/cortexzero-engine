# R18 computational-efficiency report

Measured on the study host: AMD Ryzen AI 7 350, Linux 7.0.0-44-generic,
NVMe-backed storage, Python 3.14 in the project virtualenv. No model client,
no live service, no network access by the benchmark.

## Method

`bench/resource18.py` measures each variant over the same fixture with the
same reviewed bundle. Setup cost (building the policy and the reviewed bundle)
is timed separately from execution cost. The first three cases run as warm-up
so the interpreter and the page cache are not charged to the first measured
request. Latency is measured in a second pass so the recorded decision rows
stay byte-identical to the scored rows.

CPU time comes from `getrusage` for the process and its children. Peak memory
is the maximum resident set size. Disk counters come from `/proc/self/io`. Model
calls and inference tokens are counted by the harness and asserted to be zero.

**No energy claim is made.** This host exposes no energy counter that can be
attributed to the benchmark process, so energy was not measured and is not
reported.

## Validation fixture (120 prompts)

| Variant | Median | p95 | Max | CPU util. | Peak RSS | Tasks/s |
|---|---:|---:|---:|---:|---:|---:|
| A baseline | 22.3 us | 213.7 us | 247.5 us | 0.989 | 19.6 MiB | 21077 |
| B vocabulary | 24.2 us | 178.6 us | 223.8 us | 1.00 | 19.6 MiB | 23928 |
| C compositional | 118.7 us | 272.8 us | 324.2 us | 0.999 | 21.5 MiB | 6360 |
| D contract validation | 130.8 us | 472.8 us | 565.6 us | 0.985 | 21.5 MiB | 8690 |
| E combined | 116.8 us | 270.2 us | 325.3 us | 1.00 | 21.5 MiB | 6591 |

## Development fixture (40 prompts)

| Variant | Median | p95 | Max | CPU util. | Peak RSS | Tasks/s |
|---|---:|---:|---:|---:|---:|---:|
| A baseline | 182.7 us | 204.9 us | 211.0 us | 1.00 | 19.5 MiB | 5873 |
| B vocabulary | 182.3 us | 205.7 us | 219.8 us | 0.997 | 19.5 MiB | 5828 |
| C compositional | 215.5 us | 239.2 us | 244.6 us | 1.00 | 21.3 MiB | 4676 |
| D contract validation | 251.2 us | 298.8 us | 315.8 us | 1.00 | 21.3 MiB | 4302 |
| E combined | 216.9 us | 247.8 us | 251.1 us | 0.999 | 21.3 MiB | 4419 |

## Reading the numbers

**The cost of the semantic architecture is real but small in absolute terms.**
Variant C costs **18% more median latency** than the baseline on the
development fixture (215.5 us against 182.7 us) and **1.8 MiB more resident
memory**. On the validation fixture the median difference is larger in
relative terms (118.7 us against 22.3 us) because the baseline answers very
few requests there and a refusal is much cheaper than a full semantic pass;
the p95 difference is the honest comparison at **272.8 us against 213.7 us**,
a 28% increase, because at p95 both variants are doing full work.

**Variant D is the most expensive.** Contract validation on top of the baseline
re-interprets every request with the semantic interpreter *and* validates, and
its p95 on the validation fixture is 472.8 us — nearly double the baseline.
Variant E is cheaper than D because it interprets once.

**Variant B is free.** It is within measurement noise of the baseline, as
expected: it reuses the same tokenisation and the same reviewed bundle, and
only replaces the word lists with classes.

**CPU utilisation is at or near 1.0 for every variant** because the workload
is a tight single-threaded loop with no I/O wait. This is a property of the
benchmark, not a claim about the engine in production.

**Disk I/O is negligible.** The reviewed bundle reads a small ledger file per
case; `/proc/self/io` differences are in the low kilobytes. No fixture file is
rewritten between cases.

## Model and knowledge operations

| Metric | Value |
|---|---|
| Model inference calls | 0 in every variant, asserted in the harness |
| Inference tokens | 0 |
| External services | none |
| Knowledge retrieval operations | one reviewed-bundle lookup per answered case; zero for a clarification |
| Interpretation overhead (C, E) | the semantic pass over the token list, plus the per-token trace construction |
| Validation overhead (D, E) | one intent re-interpretation plus one contract check per case |

The trace construction is the largest avoidable cost in the semantic path: it
builds a per-token record for every request, including requests that will be
refused. A production build would make the trace optional and build it only
for ambiguous requests, which would remove most of the difference. That change
was **not** made in this round because the trace is what makes every accepted
interpretation auditable, and this round's finding is precisely that the
accepted interpretations need auditing.

## Conclusion

The semantic architecture improves coverage without materially increasing
computational requirements: the cost is tens of microseconds and under 2 MiB on
a host where a single model load would cost gigabytes. The finding is that
**deterministic interpretation overhead is negligible next to the thing it is
proposed to avoid** — but this comparison is about the interpreter only, and no
model was loaded or measured in this round, so it is not a claim that the
semantic layer replaces a model.
