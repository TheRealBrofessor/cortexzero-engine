# Engineering decisions

- Base the integration on the CPU routing extension head. All three inspected heads form a linear history, and the extension contains both prior CPU evidence and the frozen difficult suite.
- Keep the weighted index available for historical comparison and type-ahead. Keep its historical clarification override confined to routing-only benchmarking.
- Encode approved routes as alternative paths over distinct semantic roles. Validate YAML references at load time. Use existing branch checks, execution policy and verification rather than deriving commands from language.
- Use the original regression suite as a compatibility check and the pre-existing difficult suite as frozen evaluation. Develop on the older dev sets and newly authored contract cases. Keep all original YAML fixtures and historical results.

## 0.3.0rc1 additions

- A word one edit from several library terms keeps every reading. Dropping the word loses recall; choosing one silently is a guess. The lattice already models alternatives, so this needed no new mechanism.
- Clause boundaries are evidence, not hard walls. A single complete reading may collect roles across clauses; two complete readings still cannot merge across them. This fixed narrative reports without weakening ambiguity handling for competing branches.
- When several read-only readings complete, the reading that consumed more distinct symbols for its own roles wins; a tie goes to the model or a clarification. The rule is deterministic and is recorded in the trace.
- A single fully validated action path outranks a read-only reading, but only after every action guard (direct request, no execution blocker, no host/address argument, verification step). Actions still require the next-turn `yes`.
- Pack-level `semantic.hosts` is data: it maps service names to hostnames so typed host extraction works for `is github down`. It is validated at load time and never produced by the model.
- Per-branch `exclude` values remain symbol comparisons. They are clause-scoped so `don't flush DNS but tell me which DNS is active` still routes to `dns-which`.
- Ambiguity labels were not chased with a global "two topics means ask" rule: measured on dev4 it cost ~20 correct routes for ~2 ambiguity wins. The gap is left documented rather than tuned away.
