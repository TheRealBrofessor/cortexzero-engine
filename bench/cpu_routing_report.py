#!/usr/bin/env python3
"""Validate and publish measured index/Lemonade/Ollama routing benchmark results."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bench.run_bench import outcome, score  # noqa: E402

import yaml  # noqa: E402


def verify_lemonade_checkpoint(models_endpoint: dict, alias: str, checkpoint: str) -> dict:
    """Return the unique benchmarked model only when alias and checkpoint both match."""
    aliases = {alias, alias.removeprefix("user.")}
    matches = [model for model in models_endpoint.get("data", [])
               if model.get("id") in aliases and model.get("checkpoint") == checkpoint]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one Lemonade model matching alias {alias} and checkpoint {checkpoint}; "
                         f"found {len(matches)}")
    return matches[0]


def extract_configuration(path: Path, configuration: str) -> dict:
    """Extract one logical configuration and recompute its declared metrics."""
    data = json.loads(path.read_text())
    results = data["results"]
    if configuration == "index":
        model = "index-only"
    else:
        models = [name for name in results if name != "index-only"]
        if len(models) != 1:
            raise ValueError(f"{path}: expected exactly one backend model, found {models}")
        model = models[0]
    result = results[model]
    rows = result["rows"]
    summary = score(rows)
    declared = result["summary"]
    for key in ("cases", "accuracy", "false_routes", "model_calls", "model_failed", "latency_mean_s"):
        if key in declared and declared[key] != summary[key]:
            raise ValueError(f"{path}: declared {key}={declared[key]!r}, recomputed {summary[key]!r}")
    return {
        "configuration": configuration,
        "model": model,
        "cases_file": data.get("cases_file"),
        "summary": summary,
        "rows": rows,
        "source": str(path),
    }


def backend_disagreements(lemonade_rows: list[dict], ollama_rows: list[dict]) -> list[dict]:
    """Return ID-keyed outcome disagreements, independent of row ordering."""
    def by_id(rows):
        ids = [r["id"] for r in rows]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate case IDs in benchmark rows")
        return {r["id"]: r for r in rows}

    lemonade, ollama = by_id(lemonade_rows), by_id(ollama_rows)
    if set(lemonade) != set(ollama):
        raise ValueError("Lemonade and Ollama case IDs differ")
    differences = []
    for case_id in sorted(lemonade):
        left, right = outcome(lemonade[case_id]), outcome(ollama[case_id])
        if left != right:
            row = lemonade[case_id]
            differences.append({
                "id": case_id,
                "category": row.get("category", "legacy"),
                "expect": row["expect"],
                "lemonade": left,
                "ollama": right,
            })
    return differences


def _single_result(run_dir: Path, suite: str, configuration: str) -> Path:
    paths = list((run_dir / suite / configuration).glob("*.json"))
    if len(paths) != 1:
        raise ValueError(f"{run_dir / suite / configuration}: expected one JSON result, found {len(paths)}")
    return paths[0]


def _validate_rows(rows: list[dict], cases: list[dict]) -> None:
    case_map = {c["id"]: c for c in cases}
    row_map = {r["id"]: r for r in rows}
    if len(case_map) != len(cases) or len(row_map) != len(rows) or set(case_map) != set(row_map):
        raise ValueError("benchmark case IDs do not exactly match the frozen case file")
    for case_id, case in case_map.items():
        row = row_map[case_id]
        for key in ("report", "expect"):
            if row[key] != case[key]:
                raise ValueError(f"{case_id}: benchmark {key} differs from the frozen case")
        if row.get("category", "legacy") != case.get("category", "legacy"):
            raise ValueError(f"{case_id}: benchmark category differs from the frozen case")


def _summary_table(configurations: dict) -> list[str]:
    lines = [
        "| Configuration | Correct | Accuracy | False routes | Model calls | Backend failures | Mean routing latency |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name in ("index", "lemonade", "ollama"):
        s = configurations[name]["summary"]
        lines.append(
            f"| {name.title()} | {s['correct']}/{s['cases']} | {100 * s['accuracy']:.1f}% | "
            f"{s['false_routes']} | {s['model_calls']} | {s['model_failed']} | {s['latency_mean_s']:.3f} s |"
        )
    return lines


def _error_lines(configurations: dict) -> list[str]:
    lines = [
        "## Most frequent incorrect outcomes (new cases)",
        "",
        "Errors are grouped by expected and observed outcome; backend failures are never valid `none` or `ask` outcomes.",
        "",
        "| Configuration | Category | Expected | Observed | Cases | Count |",
        "| --- | --- | --- | --- | --- | ---: |",
    ]
    for name in ("index", "lemonade", "ollama"):
        groups = Counter()
        for row in configurations[name]["rows"]:
            actual = outcome(row)
            if actual not in row["expect"]:
                groups[(row.get("category", "legacy"), "/".join(row["expect"]), actual, row["id"])] += 1
        aggregated = Counter()
        for (category, expected, actual, _case_id), count in groups.items():
            aggregated[(category, expected, actual)] += count
        for (category, expected, actual), count in aggregated.most_common(5):
            ids = [r["id"] for r in configurations[name]["rows"]
                   if r.get("category", "legacy") == category and "/".join(r["expect"]) == expected
                   and outcome(r) == actual and outcome(r) not in r["expect"]]
            lines.append(f"| {name.title()} | {category} | {expected} | {actual} | {', '.join(ids)} | {count} |")
    return lines


def _render_report(new: dict, regression: dict, disagreements: list[dict], regression_disagreements: list[dict],
                   metadata: dict, run_url: str, commit: str, new_hash: str, regression_hash: str) -> str:
    lines = [
        "# CPU routing extension benchmark",
        "",
        f"[Verified GitHub Actions run]({run_url}) · Tested commit `{commit}`",
        "",
        "All values below are recomputed from the archived per-case JSON. No estimated measurements are used.",
        "",
        f"## New frozen synthetic set ({new['index']['summary']['cases']} cases)",
        "",
        f"Cases: [`cases-cpu-routing-v1.yaml`](cases-cpu-routing-v1.yaml) · SHA-256 `{new_hash}`. "
        "The 10 ambiguous, 10 out-of-scope, and 10 typo-heavy cases were committed before any routing run; labels were not changed afterward.",
        "",
    ]
    lines.extend(_summary_table(new))
    lines.extend([
        "",
        "### By category",
        "",
        "| Configuration | Category | Correct | Accuracy | False routes | Model calls | Backend failures | Mean latency |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for name in ("index", "lemonade", "ollama"):
        for category, s in sorted(new[name]["summary"]["by_category"].items()):
            lines.append(
                f"| {name.title()} | {category} | {s['correct']}/{s['cases']} | {100 * s['accuracy']:.1f}% | "
                f"{s['false_routes']} | {s['model_calls']} | {s['model_failed']} | {s['latency_mean_s']:.3f} s |"
            )
    lines.extend([
        "",
        f"## Original regression set ({regression['index']['summary']['cases']} cases)",
        "",
        f"Legacy cases: [`cases-dev4.yaml`](cases-dev4.yaml) · SHA-256 `{regression_hash}`. Reported separately from the new set.",
        "",
    ])
    lines.extend(_summary_table(regression))
    lines.extend([
        "",
        "## Lemonade/Ollama disagreements (new cases)",
        "",
    ])
    if disagreements:
        lines.extend([
            "| Case ID | Category | Expected | Lemonade | Ollama |",
            "| --- | --- | --- | --- | --- |",
        ])
        for d in disagreements:
            lines.append(f"| {d['id']} | {d['category']} | {'/'.join(d['expect'])} | {d['lemonade']} | {d['ollama']} |")
    else:
        lines.append("No normalized-outcome disagreements.")
    lines.extend([
        "",
        "## Lemonade/Ollama disagreements (original regression cases)",
        "",
    ])
    if regression_disagreements:
        lines.extend([
            "| Case ID | Category | Expected | Lemonade | Ollama |",
            "| --- | --- | --- | --- | --- |",
        ])
        for d in regression_disagreements:
            lines.append(f"| {d['id']} | {d['category']} | {'/'.join(d['expect'])} | {d['lemonade']} | {d['ollama']} |")
    else:
        lines.append("No normalized-outcome disagreements.")
    lines.extend(["", ""])
    lines.extend(_error_lines(new))
    runner = metadata.get("runner", {})
    lemonade = metadata.get("lemonade", {})
    ollama = metadata.get("ollama", {})
    ollama_details = ollama.get("show_details", {})
    settings = metadata.get("settings", {})
    lines.extend([
        "",
        "## Environment and reproducibility",
        "",
        f"- Unit tests: **{metadata.get('pytest_summary', 'not recorded')}**.",
        f"- Checkpoint requested for both backends: `{metadata.get('checkpoint', 'not recorded')}`.",
        f"- Lemonade endpoint checkpoint: **{'verified' if lemonade.get('endpoint_checkpoint_verified') else 'not verified'}**.",
        f"- Ollama identity: {ollama_details.get('family', 'not recorded')} / "
        f"{ollama_details.get('parameter_size', 'not recorded')} / {ollama_details.get('quantization_level', 'not recorded')}.",
        f"- Lemonade: package `{lemonade.get('package_version', 'not recorded')}`, CLI `{lemonade.get('cli_version', 'not recorded')}`, "
        f"alias `{lemonade.get('alias', 'not recorded')}`, recipe/device `{lemonade.get('recipe', 'not recorded')}/{lemonade.get('device', 'not recorded')}`.",
        f"- Ollama: version `{ollama.get('version', 'not recorded')}`, API `{ollama.get('api_version', 'not recorded')}`, "
        f"alias `{ollama.get('alias', 'not recorded')}`, digest `{ollama.get('digest', 'not recorded')}`.",
        f"- Runner: `{runner.get('name', 'not recorded')}` `{runner.get('os', 'not recorded')}/{runner.get('arch', 'not recorded')}`, "
        f"`{runner.get('cpu_model', 'not recorded')}`, {runner.get('logical_cpus', 'not recorded')} logical CPUs, "
        f"{runner.get('memory_gib', 'not recorded')} GiB RAM, Python `{metadata.get('python', 'not recorded')}`.",
        "- Each backend received one successful warm-up request before each measured case file; warm-ups are excluded from case latency and model-call totals.",
        "- Latency is full routing time per case (including index-only fast paths), averaged from the raw per-case rows; decoding differences are recorded below.",
        "",
        "Actual common decoding/settings evidence:",
        "",
        "```json",
        json.dumps(settings, indent=2, sort_keys=True),
        "```",
        "",
        "Raw evidence and per-case results:",
        "",
        "- [Environment metadata](scored/cpu-routing-v1-environment.json)",
        "- [Lemonade model listing](scored/cpu-routing-v1-lemonade-models.txt)",
        "- [Ollama model details](scored/cpu-routing-v1-ollama-show.json)",
        "- [Ollama registry tags/digest](scored/cpu-routing-v1-ollama-tags.json)",
        "- New: [index](scored/cpu-routing-v1-index.json), [Lemonade](scored/cpu-routing-v1-lemonade.json), [Ollama](scored/cpu-routing-v1-ollama.json)",
        "- Regression: [index](scored/cpu-regression-index.json), [Lemonade](scored/cpu-regression-lemonade.json), [Ollama](scored/cpu-regression-ollama.json)",
        "- [Workflow](../.github/workflows/lemonade-benchmark.yml)",
        "",
    ])
    return "\n".join(lines)


def publish_results(run_dir: Path, new_cases: Path, regression_cases: Path, output_dir: Path,
                    report_path: Path, run_url: str, commit: str, frozen_sha256: str) -> dict:
    """Publish raw configurations and a report after validating all measured rows."""
    new_case_data = yaml.safe_load(new_cases.read_text())
    regression_case_data = yaml.safe_load(regression_cases.read_text())
    new_hash = hashlib.sha256(new_cases.read_bytes()).hexdigest()
    regression_hash = hashlib.sha256(regression_cases.read_bytes()).hexdigest()
    if new_hash != frozen_sha256:
        raise ValueError(f"frozen case SHA-256 mismatch: expected {frozen_sha256}, got {new_hash}")
    metadata = json.loads((run_dir / "environment.json").read_text())
    result = {}
    for suite, prefix, cases, case_hash in (
        ("new", "cpu-routing-v1", new_case_data, new_hash),
        ("regression", "cpu-regression", regression_case_data, regression_hash),
    ):
        configurations = {}
        for configuration in ("index", "lemonade", "ollama"):
            extracted = extract_configuration(_single_result(run_dir, suite, configuration), configuration)
            _validate_rows(extracted["rows"], cases)
            extracted["tested_commit"] = commit
            extracted["actions_run"] = run_url
            extracted["cases_sha256"] = case_hash
            configurations[configuration] = extracted
        result[suite] = configurations
    result["disagreements"] = backend_disagreements(
        result["new"]["lemonade"]["rows"], result["new"]["ollama"]["rows"])
    result["regression_disagreements"] = backend_disagreements(
        result["regression"]["lemonade"]["rows"], result["regression"]["ollama"]["rows"])
    check_errors = []
    for suite in ("new", "regression"):
        for name, configuration in result[suite].items():
            summary = configuration["summary"]
            if name == "index" and summary["model_calls"]:
                check_errors.append(f"{suite}/{name}: unexpected model calls")
            if name != "index" and not summary["model_calls"]:
                check_errors.append(f"{suite}/{name}: no measured model calls")
            if summary["model_failed"]:
                check_errors.append(f"{suite}/{name}: {summary['model_failed']} backend failures")
    result["check_errors"] = check_errors

    output_dir.mkdir(parents=True, exist_ok=True)
    for suite, prefix in (("new", "cpu-routing-v1"), ("regression", "cpu-regression")):
        for name, configuration in result[suite].items():
            (output_dir / f"{prefix}-{name}.json").write_text(
                json.dumps(configuration, indent=1, ensure_ascii=False))
    environment = dict(metadata)
    environment.update({
        "tested_commit": commit,
        "actions_run": run_url,
        "new_cases_sha256": new_hash,
        "regression_cases_sha256": regression_hash,
        "check_errors": check_errors,
    })
    (output_dir / "cpu-routing-v1-environment.json").write_text(json.dumps(environment, indent=2, ensure_ascii=False))
    for filename in ("lemonade-models.txt", "ollama-show.json", "ollama-tags.json", "pytest.txt"):
        source = run_dir / filename
        if source.exists():
            shutil.copyfile(source, output_dir / f"cpu-routing-v1-{filename}")
    report_path.write_text(_render_report(
        result["new"], result["regression"], result["disagreements"], result["regression_disagreements"],
        metadata, run_url, commit, new_hash, regression_hash))
    return result


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--new-cases", type=Path, default=ROOT / "bench/cases-cpu-routing-v1.yaml")
    parser.add_argument("--regression-cases", type=Path, default=ROOT / "bench/cases-dev4.yaml")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "bench/scored")
    parser.add_argument("--report", type=Path, default=ROOT / "bench/CPU_ROUTING_EXTENSION_RESULTS.md")
    parser.add_argument("--run-url", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--frozen-sha256", required=True)
    args = parser.parse_args()
    result = publish_results(args.run_dir, args.new_cases, args.regression_cases, args.output_dir,
                             args.report, args.run_url, args.commit, args.frozen_sha256)
    for suite in ("new", "regression"):
        for name, configuration in result[suite].items():
            s = configuration["summary"]
            print(f"{suite}/{name}: {s['correct']}/{s['cases']} ({100 * s['accuracy']:.1f}%), "
                  f"false routes {s['false_routes']}, calls {s['model_calls']}, failures {s['model_failed']}")
    print(f"-> {args.report}")
    if result["check_errors"]:
        for error in result["check_errors"]:
            print(f"CHECK FAILED: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
