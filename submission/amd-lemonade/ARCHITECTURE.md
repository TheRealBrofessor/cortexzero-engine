# Progressive semantic routing

Cortex Zero couples a finite-state semantic parser to a versioned YAML knowledge library. It uses a 1B-class model through Lemonade for a narrow decision when several read-only interpretations each pass validation. A successful model response contains one offered bucket ID, `ask`, or `none`.

```mermaid
flowchart TD
  Q[Raw request] --> S{Safety rules}
  S -->|Match| SR[Return the prescribed safety response]
  S -->|Clear| T[Tokenize and recognize phrase spans]
  T --> P[Advance candidate paths through typed symbols]
  P --> V{Validate intent, scope, parameters and context}
  V -->|One admissible path| R[ROUTE]
  V -->|Several compatible read-only paths| M{Optional Lemonade decision}
  V -->|Unresolved or incomplete| A[ASK]
  V -->|Unsupported| N[NONE]
  M -->|Valid bucket| R
  M -->|Clarification| A
  M -->|Decline or failure| N
  R --> H{YAML bucket}
  H -->|Answer| O[Return fixed text and sources]
  H -->|Check| E[Validate argv and run read-only checks]
  H -->|Action| C[Show preview and await next-turn consent]
  C -->|Explicit yes| X[Validate argv, run and verify]
  SR --> L[Turn evidence]
  A --> L
  N --> L
  O --> L
  E --> L
  X --> L
  L --> F[Session-local context]
```

## State and transitions

The phrase trie can emit more than one typed symbol for a span. A transition adds the semantic evidence and advances any path waiting for that role. Alternate segmentations remain in a bounded lattice so that a long phrase can be reconsidered when it leaves a required role unfilled. An alternative ordering reaches the same bucket when it supplies equivalent intent, entity and scope evidence. A negation, conflicting request or unsupported target can prevent an otherwise complete path from resolving.

```mermaid
flowchart LR
  O[Change] --> OE[Add DNS entity]
  E[DNS] --> EO[Add change operation]
  OE --> P[Resolve computer target and resolver address]
  EO --> P
  P --> V{Scope and parameters valid}
  V -->|Yes| B[net.dns-change guide]
  V -->|Incomplete| Q[Ask for missing information]
  V -->|Unsupported target| N[Decline]
```

The trace includes text before and after normalization, phrase spans, accumulated symbols, active and removed paths, required roles still missing, rejection explanations, final scope and the validated bucket. Selection uses path completion and guards. The weighted index remains available to historical benchmarks and type-ahead.

## 0.3.0rc1 selection rules

The release candidate makes four bounded additions to the same architecture. None of them lets a phrase overlap score finish a path.

- **Misspellings stay as alternative readings.** A word within one edit of several library terms keeps all of them as trie alternatives; the parse decides. A correction is recorded only when exactly one library term is one edit away. This is what makes `devics`, `interent`, `cahle` and similar forms route without a spelling guess.
- **One complete reading may span clauses.** A report often puts the subject and the symptom in different clauses (`internet ... but downloads ... slow`). When exactly one branch has every role, its evidence may be collected across those clauses. When two branches each complete, the clause a role came from still governs target and exclusion checks.
- **The strongest grounded reading wins; ties still ask.** Among complete read-only readings, the one that consumed more distinct symbols for its own roles is selected. Equal evidence goes to the model when one is configured, otherwise it becomes a clarification. A single directly requested action outranks a read-only reading.
- **Exclusions are symbol-based.** A branch's `exclude` list removes a reading when one of those symbols is anchored in the clauses that matter, which keeps `dns-which` from answering a change request and `speed` from answering a bandwidth-hog report.

Pack-level `semantic.hosts` maps common service names (`github`, `youtube`, `gmail`, ...) to hostnames. A recognized name emits a site entity and a typed host, so the existing host-parameter extraction can use it. It is data, reviewed with the pack, not a model output.

Conversation state is local to an engine instance. A read-only route can use an explicit reference to a prior topic, and a pending missing-value clarification can accept a single validated host or port. Actions require explicit current-turn intent and entity. Consent is valid for the immediately following turn only and is consumed before the action runs.

## Pack schema

The pack's `semantic.lexicon` maps roles to canonical symbols and phrase lists. Supported roles are `intent`, `entity`, `cue`, `target` and `outside`. `semantic.hosts` maps service names to hostnames for the typed `host` parameter. A path requires its entity and an intent or cue. Values within a role are alternatives. The roles inside a path must all match. The paths for a bucket are alternatives. Dynamic host/address symbols come from typed tokens.

```yaml
semantic:
  paths:
  - entity: [dns]
    intent: [change]
  exclude: [dns-cache]
  targets: [computer, router, network]
```

Use `required` for typed `host`, `port` or `resolver` values and `context` for required session fields. Existing `text`, `sources`, `steps`, `slots`, `risk` and `verify` fields define the trusted answer or execution behavior. `cz pack validate` checks schema and symbol references at load time. Changes to supported command forms require a separate policy change. The weighted suggestion cache contains derived index tables. The engine reads bucket definitions and safety rules from YAML at runtime.

## Trust boundaries

- A model choice cannot create a bucket or supply command arguments. A model `ASK` remains a clarification.
- Only a validated action path can produce a consent preview. Network settings change only after a separate exact affirmative reply in the same session.
- Programs and argument forms are checked at pack load and again by the runner. Commands use direct argv, closed stdin, a restricted environment and bounded timeouts.
- DNS and HTTPS checks are diagnostics. Literal private addresses are rejected for user-provided host slots. Hostname validation checks the name and does not establish network egress isolation.
- Documents produce separate review artifacts with source hashes and evidence spans. Human approval and pack authoring happen outside ingestion.

[Document ingestion](INGESTION.md) · [Lemonade configuration](LEMONADE.md) · [Research notes](../../.cortex-mission/RESEARCH.md)
