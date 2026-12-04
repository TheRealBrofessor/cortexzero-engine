# AMD Lemonade Developer Challenge project description

**Project name** Cortex Zero

**Team** Purkora

**Repository** The Cortex Zero release candidate branch provides the code and public knowledge packs under Apache-2.0. [Cortex Zero on GitHub](https://github.com/TheRealBrofessor/cortexzero-engine/tree/codex/cortexzero-lemonade-release)

**Description**

Cortex Zero is a local help engine for home-network diagnostics. Its parser uses each recognized word or phrase to update an explicit semantic state. The state retains candidate destinations until it can validate the requested operation, entity, device scope and required parameters. A user can inspect the transitions behind each decision with `cz trace`.

The engine uses Lemonade to run a compact local router for a limited set of decisions between validated read-only interpretations. Most regular paths use the deterministic parser. Knowledge packs carry the answers, argument templates, approved actions and verification rules. A user must approve a state-changing action before it runs. Authors can expand packs by adding YAML definitions with evidence and sources.

**Evaluation**

See the linked results for case counts, baseline and progressive configurations, model invocation, false routes, refusals, latency, hardware, and the limits of the current release. [Measured results](RESULTS.md) · [Lemonade setup and hardware](LEMONADE.md)

**Owner review**

The submission description and evidence are prepared for owner review. [Official challenge information](https://www.amd.com/en/developer/resources/technical-articles/2026/join-the-lemonade-developer-challenge.html) · [Installation](INSTALL.md) · [Demonstration](DEMO.md)
