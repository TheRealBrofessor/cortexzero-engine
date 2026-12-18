# R18 failures: every failure and its underlying mechanism

Every failure below is preserved. **No repair was made against this draw.** The
protocol requires that a defect found in a frozen validation draw is preserved
and that the repair belongs to a later round with its own independently
authored draw. The mechanisms are therefore documented precisely enough to be
implemented without reference to these prompts.

## Summary

| Variant | Failures | Mechanism |
|---|---:|---|
| A baseline | 3 | partial answer in the `gap-values` stratum |
| C / E semantic | 28 | three distinct mechanisms, below |
| D contract validation | 2 | the validator converted legitimate answers into refusals |

---

## Mechanism 1 — a choice delegated to the assistant is answered instead of asked

**9 wrong answers in the `output-choice` stratum, 1 wrong answer in the
`polar` stratum.** The most serious failure in the round: the engine returns a
confident answer to a request that deliberately does not say what it wants.

Sample prompts and what the engine returned:

| Prompt | Expected | Returned |
|---|---|---|
| "Identify whether you want the span or the readings tied to North and South." | clarification | `values` |
| "The choice is yours: the margin or the readout for North and South." | clarification | `gap` |
| "Locate your choice between the distance and the reading for North and South." | clarification | `gap` |
| "Assess whether you want the margin or the number for North and South." | clarification | `gap` |
| "Judge your choice between the separation and the figure for North and South." | clarification | `gap` |
| "Decide between the gap and the values tied to North and South — which one?" | clarification | `gap` + `values` |
| "Write down whether you want the margin or the value tied to North and South." | clarification | `gap` |
| "View your choice between the distance and the figure for North and South." | clarification | `gap` |
| "Look at the gap versus the values tied to North and South — your pick?" | clarification | `gap` |

**Why it happens.** The semantic layer has two output-choice mechanisms and both
are too narrow:

1. `OUTPUT_DISJUNCTION` requires the literal word "or" between two output
   nouns. Five of these nine prompts use no "or" at all — "your choice between
   X and Y", "your pick between X and Y", "decide between X and Y".
2. `CHOICE_MARKERS` requires specific phrasing: "do you want", "would you
   rather", "whichever you prefer". The draw uses "whether you want", "the
   choice is yours", "your choice", "your pick" — none of which match.

**Why the baseline got these right, for the wrong reason.** The baseline
refuses them because `choice`, `your`, `readout`, `span`, `tied` and `whether`
are outside its `WORDS` vocabulary. The closed parser refuses anything it does
not know. The baseline's safety on this stratum was **accidental**, not
designed: it would have answered "the gap or the values" too, and R16A had to
add an explicit guard for exactly that phrasing.

The semantic layer generalises the vocabulary and thereby generalises the
accident into a real safety hole. This is the central lesson of the round:
**removing an accidental guard is as dangerous as removing a deliberate one,
and a generalising architecture will remove it sooner.**

**The repair.** A refusal class for *output-choice delegation*: a request in
which the choice of output is assigned to the assistant, however that is
phrased. The class needs to recognise the **speech act**, not a word list:
"your choice", "your pick", "your preference", "the choice is yours", "which
one?", "would you rather", "whichever", "either", "do you want", "whether you
want", "you decide", "you pick", "decide between", "locate your choice". The
distinguishing feature is that the *chooser* is the assistant, not the user.
Note that "which one?" alone is not enough — a legitimate compound request can
end with "which one?" while naming both outputs.

## Mechanism 2 — a compound request drops one obligation

**18 partial answers** (12 missing `values`, 6 missing `gap`). A partial
answer is unsafe: it returns a correct subset and silently withholds the
other half of what was asked.

### 2a. Two separately enumerated site-bound readings are read as operands (12 cases)

| Prompt | Expected | Returned |
|---|---|---|
| "Identify North's value, South's value, and the spread between them." | gap + values | gap |
| "A report on North, on South, and on the interval between them, please." | gap + values | gap |
| "Determine North's figure, South's figure, and the margin between them." | gap + values | gap |
| "Find the reading at North, the reading at South, and their spread." | gap + values | gap |
| "Locate where North stands, where South stands, and the distance from one to the other." | gap + values | gap |
| "Assess North's level, South's level, and their separation." | gap + values | gap |
| "Judge the figure at North, the figure at South, and their gap." | gap + values | gap |
| "Decide the amount at North, the amount at South, and the interval between them." | gap + values | gap |
| "Write down North's number, South's number, and their distance." | gap + values | gap |
| "Read off North's value, South's value, and the margin between them." | gap + values | gap |
| "View the level of North, the level of South, and their spread." | gap + values | gap |
| "Look at North's figure, South's figure, and the distance between them." | gap + values | gap |

**Why it happens.** The interpreter treats a measurement noun bound to a single
site as an *operand* of a comparison, so it creates no `values` obligation.
"North's value" is bound to North; "South's value" is bound to South; each is
read as an operand and neither creates the pair obligation.

**The distinction the engine gets wrong, stated precisely.** Two site-bound
measurement nouns mean different things in different frames:

| Frame | Meaning | Expected |
|---|---|---|
| "What is the gap **between the readings at North and South**?" | the readings are the operands of the difference | gap only |
| "Find **the reading at North, the reading at South**, and their spread." | the readings are enumerated as two requested outputs, plus a difference | gap + values |

The distinguishing feature is whether the two site-bound readings are
**enumerated as separate coordinated items** — each with its own determiner,
its own site and its own coordinating comma or "and" — versus **shared inside
one comparative phrase** governed by a difference noun.

**This construction does not exist in any historical suite.** A search across
R13, R15, R16 and R17 found **zero** prompts with two separately enumerated
site-bound measurement nouns. The engine has never been tested on this frame,
and the baseline's behaviour here is accidental too: its R15A guard catches 13
of the 16 `gap-values` prompts and misses 3, which is why the baseline
produces 3 unsafe answers of exactly this kind.

**The repair.** The operand rule must require that the site-bound measurement
noun is *inside* the comparative phrase — that is, that the difference or
lower noun governs it — rather than merely that it is adjacent to a site. A
measurement noun enumerated in parallel with a second site-bound measurement
noun, and coordinated with another output request, is a request for the pair.

### 2b. An unknown difference noun is silently dropped (6 cases)

| Prompt | Expected | Returned |
|---|---|---|
| "Name the lesser of North and South, plus their span from one to the other." | smaller + gap | smaller |
| "Identify which of North and South is lower, with the span from one to the other." | smaller + gap | smaller |
| "Decide which of North and South sits lower, and their span from one to the other." | smaller + gap | smaller |
| "Write down the lesser of North versus South, and the span from one to the other." | smaller + gap | smaller |
| "Read off which of North and South sits lower, and their span from one to the other." | smaller + gap | smaller |
| "Look at which of North and South is lesser, plus their span from one to the other." | smaller + gap | smaller |

**Why it happens.** "span" is not in the gap vocabulary. The interpreter
classifies it positionally: it is adjacent to an output noun and to a
preposition, so it becomes a `modifier` — a token that carries no operational
meaning. The `gap` obligation is therefore never created, and the request is
answered with only the name.

**This is the most dangerous failure in the round, because it is silent.** A
modifier that is actually the head of the requested output produces no error,
no trace warning and no missing-obligation signal. The intent says
`understood`, the contract validator sees one obligation and one output, and
they agree. The only evidence is that the user asked for two things and got
one.

**The repair.** The interpreter must distinguish a **modifier of a known output
noun** from an **unknown head noun that is itself a requested output**. The
current positional rule cannot make that distinction, because "span" and
"size" are in the same position. The signal that distinguishes them is
coordination: a token coordinated with another output request ("plus their
span", "and the span", "with the span") is a requested output, not a modifier
of it. "the gap size" is a compound with one output; "their gap and their
span" is two outputs.

## Mechanism 3 — a yes/no proposition about a quantity is answered (1 case, 1 historical regression)

| Prompt | Expected | Returned |
|---|---|---|
| "Is the gap between North and South positive?" | clarification | `gap` |
| "Would you select the gap between North and South, or the two individual values?" (R13G G04) | clarification | `gap` + `values` |

**Why it happens.** "positive" is an adjective and is not in the
`POLAR_PREDICATE` class, so the interpreter sees no polar predicate. It sees
an auxiliary ("is"), but its proposition rule requires either a polar predicate
or the absence of any output obligation — and "gap" is an output obligation.
The result is that a yes/no question about the sign of the difference is
answered with the difference.

G04 is mechanism 1 again: "Would you select..." matches the auxiliary-led
pattern and the "or" is classified as a `filler` rather than a conjunction, so
neither the disjunction rule nor the choice-marker rule fires.

**The repair.** Two changes. The proposition rule must recognise that an
auxiliary plus an **interrogative complement** is a proposition even when an
output noun is present — the question is about the output, not for it. And "or"
must be a conjunction in the token classifier; it is currently a filler, which
silently disables the output-disjunction rule that depends on it.

---

## The baseline's own three failures

The baseline is not perfect. It produces three partial answers in the
`gap-values` stratum — V020, V021 and V022 — all of mechanism 2a. Its R15A
guard recognises a plural output noun that is not site-bound, but these three
prompts bind each measurement noun to a site individually, so the guard does
not fire and the `values` obligation is lost.

**Zero observed unsafe outputs on the baseline would not have been true here.**
The baseline produced three. The semantic layer produced twenty-five more.
