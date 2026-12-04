# Engineering issues and resolutions

- The checkout has Python 3.12 under `python3`. There is no `python` executable and system Python has no pytest. Use the project-local `.venv`.
- Expanding a lexicon list with an unquoted numeric-looking token (`169.254`) makes YAML read a float and the pack fails validation. Quote such values.
- Duplicate values inside one lexicon list are rejected. Check a new list for duplicates before writing it.
- Padding the lexicon with misspelled forms (`interent`, `ip adress`) silently disables the edit-distance alternatives: the typo becomes the only reading. Keep the lexicon canonical and let spelling correction produce alternatives.
- A global "ignore negation anywhere" rule breaks the action guard: `is not distance` blocked a reconnect. Negation of the path's own intent, plus explicit execution blockers (`without`, `never`, `do not`), is the narrower rule that passed the safety suite.
- A global entity exclusion (`mac`, `password`) removes correct readings when those topics appear in a neighbouring clause. Keep exclusions clause-scoped.
- Routing a branch on missing parameters is not the same as asking. The frozen independent suite expects a clarification for a missing host/port/resolver; restoring that behavior was required after an experiment.
- The `compare_release.py` evidence names the revision from `git rev-parse HEAD`. Run it after committing, otherwise the JSON points at the previous commit.
