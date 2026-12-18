# Digest provenance rule adopted in Round 17

Two different author reports gave two different SHA-256 digests for the same delivered file. Neither matched the file on disk. The file itself was unchanged since it was rejected (same mtime, same digest).

**Therefore: no digest reported by an author, subagent or tool summary is ever used as evidence.** Every digest that appears in a protocol, rejection record, gate log, manifest or report is computed locally from the delivered file at the moment it is used. A mismatch between a reported digest and the delivered file is recorded, not ignored, and the locally computed value is authoritative.

This rule was applied to every draw in R17 and is the reason the two rejection records are internally consistent: the archived rejected file and the digest pinned beside it match exactly.
