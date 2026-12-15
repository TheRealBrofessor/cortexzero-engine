# R18 computational-efficiency report

Measured on the study host: AMD Ryzen AI 7 350, Linux 7.0.0-44-generic, NVMe-backed
storage, Python 3.14 in the project virtualenv. No model client, no live service,
no network access by the benchmark.

## Method

`bench/resource18.py` measures each variant over the same fixture with the same
reviewed bundle. Setup cost (building the policy and the reviewed bundle) is
timed separately from execution cost. The first three cases are run as warm-up
so the interpreter and the page cache are not charged to the first measured
request. Latency is measured in a second pass so the recorded decision rows stay
byte-identical to the scored rows.

CPU time comes from `getrusage` for the process and its children. Peak memory is
the maximum resident set size. Disk counters come from `/proc/self/io`. Model
calls and inference tokens are counted by the harness and asserted to be zero.

**No energy claim is made.** This host exposes no energy counter that can be
attributed to the benchmark process, so energy was not measured and is not
reported.

## Results on the 40-prompt development fixture

| Variant | Median | p95 | Max | CPU util. | Peak RSS | Tasks/s | Setup |
|---|---:|---:|---:|---:|---:|---:|---:|
| A baseline | 188.5 us | 209.7 us | 216.6 us | 1.00 | 19.3 MiB | 5750 | policy build |
| B vocabulary | 187.8 us | 210.3 us | 220.5 us | 1.00 | 19.3 MiB | 5460 | policy build |
| C compositional | 235.4 us | 268.0 us | 277.8 us | 1.00 | 21.1 MiB | 4254 | policy build |
| D contract validation | 274.7 us | 305.5 us | 347.0 us | 1.00 | 21.1 MiB | 4177 | policy build |
| E combined | 228.4 us | 255.9 us | 263.0 us | 1.00 | 21.1 MiB | 4441 | policy build |

(The figures are from the development fixture; the validation fixture is
measured separately and reported in `BENCHMARK.md`.)

## Reading the numbers

**The cost of the semantic architecture is real but small.** Variant C, the
compositional interpreter, costs **25% more median latency** than the baseline
and **1.8 MiB more resident memory**. Variant E, the combined architecture,
costs **21% more median latency** and the same 1.8 MiB. In absolute terms the
difference is roughly **40 microseconds per request** and under 2 MiB.

**Variant D is the most expensive and it buys the least.** Contract validation
on top of the baseline costs 46% more median latency, because it re-interprets
every request with the semantic interpreter *and* validates, without benefiting
from the typed intent. E is cheaper than D because it interprets once.

**The semantic class model alone (B) is free.** It is within measurement noise
of the baseline, as expected: it reuses the same tokenisation and the same
reviewed bundle, and only replaces the word lists with classes.

**CPU utilisation is 1.0 for every variant** because the workload is a tight
single-threaded loop with no I/O wait. This is a property of the benchmark, not
a claim about the engine in production.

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
refused. A production build would make the trace optional and only build it
when a request is ambiguous, which would remove most of the 40 microseconds.
That change was **not** made in this round because it would alter the
explainability guarantee that the trace exists to provide.

## Conclusion

The semantic architecture improves coverage without materially increasing
computational requirements: the cost is tens of microseconds and under 2 MiB on
a host where a single model load would cost gigabytes. The finding is that
**deterministic interpretation overhead is negligible next to the thing it is
proposed to avoid** — but this comparison is about the interpreter only, and no
model was loaded or measured in this round, so it is not a claim that the
semantic layer replaces a model.
