# Install Cortex Zero 0.3.0rc1

Use Python 3.10 or newer. The bundled diagnostics and actions use Linux tools including NetworkManager, iproute2 and systemd-resolved. The deterministic router, trace and ingestion can run without those tools. The measured configurations use Python 3.12 on Ubuntu 24.04.

```sh
git clone --branch codex/cortexzero-lemonade-release https://github.com/TheRealBrofessor/cortexzero-engine.git
cd cortexzero-engine
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-release.txt
.venv/bin/python -m pip install --no-deps -e .
.venv/bin/cz pack validate
.venv/bin/cz trace 'change my computer DNS to 9.9.9.9'
```

For a standalone installation outside the repository, build the wheel and install it in a separate environment. The wheel bundles the two public packs.

```sh
mkdir -p dist
.venv/bin/python -m pip wheel --no-deps --wheel-dir dist .
.venv/bin/python -m pip install --no-deps dist/czengine-0.3.0rc1-py3-none-any.whl
```

The release candidate was verified this way: the wheel installed into a clean virtual environment
outside the checkout, `cz pack validate` found both bundled packs with 0 errors and 0 warnings, and
`cz trace 'change my computer DNS to 9.9.9.9'` routed to `net.dns-change` with resolver `9.9.9.9`
without executing a command.

Install test dependencies with `.venv/bin/python -m pip install -r requirements-release-test.txt`. Run the suite with `.venv/bin/python -m pytest -q -rs`. The real-network tests use a separately running Lemonade endpoint and the model specified in its setup guide. [Lemonade setup](LEMONADE.md)

Runtime options include `--pack DIR`, `CZ_PACKS` for an alternate packs directory, and `--evidence PATH` for the JSONL turn log. Pass an empty evidence path to disable the turn log. Log entries include request text and local diagnostic outputs. Trace output is written to stdout and performs no bucket execution or evidence-log write.

Cortex Zero uses the installed YAML packs and no inference by default. To configure local inference, start Lemonade and pass `--backend lemonade --model user.CortexZero-Gemma`. The default Lemonade URL is `http://127.0.0.1:13305`. For repeated sessions, set `CZ_BACKEND`, `CZ_MODEL` and optionally `CZ_MODEL_URL`. Model calls are selective. Use `trace` to see whether an input invoked the configured model.

[Architecture](ARCHITECTURE.md) · [Demonstration](DEMO.md) · [Model and dependency inventory](INVENTORY.md)
