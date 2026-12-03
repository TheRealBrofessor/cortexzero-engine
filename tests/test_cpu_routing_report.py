"""Tests for publishing measured CPU routing results."""
import hashlib
import json

import pytest

from bench.run_bench import score


def row(case_id, expected, got=None, decided_by="none", category="ambiguous", model_called=False):
    return {
        "id": case_id,
        "report": f"prompt {case_id}",
        "expect": [expected],
        "got": got,
        "decided_by": decided_by,
        "seconds": 0.1,
        "category": category,
        "model_called": model_called,
        "model_seconds": 0.01 if model_called else 0.0,
    }


def write_run(path, index_rows, model_rows=None):
    model_rows = index_rows if model_rows is None else model_rows
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "cases_file": "cases.yaml",
        "results": {
            "index-only": {"summary": score(index_rows), "rows": index_rows},
            "model-alias": {"summary": score(model_rows), "rows": model_rows},
        },
    }))


def test_extract_configuration_returns_one_measured_configuration(tmp_path):
    from bench.cpu_routing_report import extract_configuration

    index_rows = [row("one", "ask")]
    model_rows = [row("one", "ask", decided_by="ask", model_called=True)]
    path = tmp_path / "run.json"
    write_run(path, index_rows, model_rows)
    index = extract_configuration(path, "index")
    model = extract_configuration(path, "lemonade")
    assert index["configuration"] == "index"
    assert index["summary"]["model_calls"] == 0
    assert model["configuration"] == "lemonade"
    assert model["model"] == "model-alias"
    assert model["summary"]["correct"] == 1
    assert model["rows"] == model_rows


def test_backend_disagreements_are_id_keyed_and_use_normalized_outcomes():
    from bench.cpu_routing_report import backend_disagreements

    lemonade = [
        row("one", "ask"),
        row("two", "net.speed", got="net.speed", decided_by="model", model_called=True),
    ]
    ollama = [
        row("two", "net.speed", got="net.speed", decided_by="model", model_called=True),
        row("one", "ask", decided_by="model-failed", model_called=True),
    ]
    assert backend_disagreements(lemonade, ollama) == [{
        "id": "one",
        "category": "ambiguous",
        "expect": ["ask"],
        "lemonade": "none",
        "ollama": "backend-failure",
    }]


def test_publish_results_writes_raw_configurations_and_measured_report(tmp_path):
    from bench.cpu_routing_report import publish_results

    run_dir = tmp_path / "run"
    new_cases = tmp_path / "new.yaml"
    new_cases.write_text(json.dumps([
        {"id": "one", "report": "prompt one", "expect": ["ask"], "category": "ambiguous", "rationale": "r"},
        {"id": "two", "report": "prompt two", "expect": ["none"], "category": "out-of-scope", "rationale": "r"},
    ]))
    regression_cases = tmp_path / "regression.yaml"
    regression_cases.write_text(json.dumps([
        {"id": "old", "report": "prompt old", "expect": ["net.speed"]},
    ]))
    new_rows = {
        "index": [row("one", "ask"), row("two", "none", category="out-of-scope")],
        "lemonade": [row("one", "ask", decided_by="ask", model_called=True),
                     row("two", "none", got="net.speed", decided_by="model", category="out-of-scope", model_called=True)],
        "ollama": [row("one", "ask", decided_by="none-model", model_called=True),
                   row("two", "none", decided_by="none-model", category="out-of-scope", model_called=True)],
    }
    old_rows = {
        "index": [row("old", "net.speed", got="net.speed", decided_by="index", category="legacy")],
        "lemonade": [row("old", "net.speed", got="net.speed", decided_by="model", category="legacy", model_called=True)],
        "ollama": [row("old", "net.speed", got="net.dns-change", decided_by="model", category="legacy", model_called=True)],
    }
    for suite, rows_by_config in (("new", new_rows), ("regression", old_rows)):
        for config, rows in rows_by_config.items():
            path = run_dir / suite / config / "result.json"
            if config == "index":
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps({"results": {"index-only": {"summary": score(rows), "rows": rows}}}))
            else:
                write_run(path, new_rows["index"] if suite == "new" else old_rows["index"], rows)
    metadata = {
        "checkpoint": "ggml-org/gemma-3-1b-it-GGUF:Q4_K_M",
        "pytest_summary": "70 passed, 9 skipped",
        "runner": {"os": "Linux", "arch": "X64", "cpu_model": "Test CPU", "logical_cpus": 4},
        "lemonade": {"package_version": "1.0", "alias": "model-alias", "device": "cpu",
                     "endpoint_checkpoint_verified": True},
        "ollama": {"version": "2.0", "alias": "model-alias", "digest": "sha256:abc",
                   "show_details": {"family": "gemma3", "parameter_size": "1,000M", "quantization_level": "Q4_K_M"}},
        "settings": {"temperature": 0, "seed": 42, "max_tokens": 32},
    }
    (run_dir / "environment.json").write_text(json.dumps(metadata))
    output_dir = tmp_path / "scored"
    report_path = tmp_path / "REPORT.md"
    commit = "a" * 40
    result = publish_results(
        run_dir=run_dir,
        new_cases=new_cases,
        regression_cases=regression_cases,
        output_dir=output_dir,
        report_path=report_path,
        run_url="https://example.test/run/1",
        commit=commit,
        frozen_sha256=hashlib.sha256(new_cases.read_bytes()).hexdigest(),
    )
    assert result["new"]["lemonade"]["summary"]["correct"] == 1
    assert [d["id"] for d in result["disagreements"]] == ["one", "two"]
    assert [d["id"] for d in result["regression_disagreements"]] == ["old"]
    for suite in ("cpu-routing-v1", "cpu-regression"):
        for config in ("index", "lemonade", "ollama"):
            assert (output_dir / f"{suite}-{config}.json").exists()
    report = report_path.read_text()
    assert "https://example.test/run/1" in report
    assert "1/2" in report and "1/1" in report
    assert "ggml-org/gemma-3-1b-it-GGUF:Q4_K_M" in report
    assert "Lemonade endpoint checkpoint: **verified**" in report
    assert "Ollama identity: gemma3 / 1,000M / Q4_K_M" in report
    assert "70 passed, 9 skipped" in report
    assert "| one |" in report and "| two |" in report and "| old |" in report


def test_lemonade_checkpoint_verification_requires_the_unique_target_alias():
    from bench.cpu_routing_report import verify_lemonade_checkpoint

    checkpoint = "ggml-org/gemma-3-1b-it-GGUF:Q4_K_M"
    target = {"id": "CortexZero-Gemma", "checkpoint": checkpoint, "recipe_options": {"device": "cpu"}}
    endpoint = {"data": [{"id": "Another-Model", "checkpoint": checkpoint}, target]}
    assert verify_lemonade_checkpoint(endpoint, "user.CortexZero-Gemma", checkpoint) == target

    with pytest.raises(ValueError, match="exactly one"):
        verify_lemonade_checkpoint(endpoint, "user.Missing-Model", checkpoint)
    with pytest.raises(ValueError, match="exactly one"):
        verify_lemonade_checkpoint({"data": [target, dict(target)]}, "user.CortexZero-Gemma", checkpoint)
