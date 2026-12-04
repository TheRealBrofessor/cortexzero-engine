#!/usr/bin/env python3
"""Evaluate historical weighted and progressive routing with identical frozen inputs."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import statistics
import sys
import threading
import time
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bench.cpu_routing_report import verify_lemonade_checkpoint
from bench.run_bench import outcome, score, warm_up
from czengine.index import Index
from czengine.library import load_packs
from czengine.model import OpenAICompatRouterModel
from czengine.normalize import Normalizer
from czengine.router import Router
from czengine.semantic import SemanticRouter


class MemorySampler:
    """Sample process RSS and any VRAM counters visible to the Linux host."""

    def __init__(self, server_pid: int | None):
        self.server_pid = server_pid
        self.vram_paths = sorted(Path("/sys/class/drm").glob("card*/device/mem_info_vram_used"))
        self.peak = {}
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._poll, daemon=True)

    @staticmethod
    def _rss(pid: int, descendants: bool = False) -> int:
        try:
            stat = Path(f"/proc/{pid}/status").read_text()
        except (OSError, ValueError):
            return 0
        rss = next((int(line.split()[1]) for line in stat.splitlines() if line.startswith("VmRSS:")), 0) * 1024
        if descendants:
            children = set()
            for child_list in Path(f"/proc/{pid}/task").glob("*/children"):
                try:
                    children.update(map(int, child_list.read_text().split()))
                except OSError:
                    continue
            rss += sum(MemorySampler._rss(child, True) for child in children)
        return rss

    def sample(self):
        observations = {"python_rss_bytes": self._rss(os.getpid())}
        if self.server_pid:
            observations["lemonade_process_tree_rss_bytes"] = self._rss(self.server_pid, True)
        for path in self.vram_paths:
            try:
                observations[f"{path.parts[-3]}_host_vram_used_bytes"] = int(path.read_text())
            except (OSError, ValueError):
                continue
        for key, value in observations.items():
            if value:
                self.peak[key] = max(self.peak.get(key, 0), value)

    def _poll(self):
        while not self.stop.wait(0.05):
            self.sample()

    def __enter__(self):
        self.sample()
        self.thread.start()
        return self

    def __exit__(self, *unused):
        self.stop.set()
        self.thread.join()
        self.sample()


def host_metadata() -> dict:
    cpuinfo = Path("/proc/cpuinfo").read_text() if Path("/proc/cpuinfo").exists() else ""
    meminfo = Path("/proc/meminfo").read_text() if Path("/proc/meminfo").exists() else ""
    dictionary = Path("/usr/share/dict/words")
    return {
        "platform": platform.platform(), "python": platform.python_version(),
        "cpu": next((line.split(":", 1)[1].strip() for line in cpuinfo.splitlines()
                     if line.startswith("model name")), platform.processor()),
        "memory_total_bytes": next((int(line.split()[1]) * 1024 for line in meminfo.splitlines()
                                    if line.startswith("MemTotal:")), None),
        "logical_cpus": os.cpu_count(),
        "available_cpus": len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count(),
        "system_dictionary_sha256": hashlib.sha256(dictionary.read_bytes()).hexdigest() if dictionary.exists() else None,
    }


def load_cases(path: Path) -> tuple[list[dict], str]:
    raw = path.read_bytes()
    cases = yaml.safe_load(raw)
    if not cases or len({case["id"] for case in cases}) != len(cases):
        raise ValueError(f"{path}: empty dataset or duplicate IDs")
    return cases, hashlib.sha256(raw).hexdigest()


def run_configuration(cases: list[dict], route, server_pid: int | None) -> dict:
    rows = []
    started = time.perf_counter()
    with MemorySampler(server_pid) as sampler:
        for case in cases:
            begin = time.perf_counter()
            answer = route(case["report"])
            elapsed = time.perf_counter() - begin
            state = getattr(answer, "state", None)
            extracted = ({key: getattr(state, key) for key in ("operation", "entity", "scope", "parameters", "target")}
                         if state is not None else {})
            row = {
                "id": case["id"], "report": case["report"], "expect": case["expect"],
                "category": case.get("category", "legacy"), "got": answer.branch_id,
                "decided_by": answer.decided_by, "model_called": answer.model_invoked,
                "structured_valid": answer.structured_valid, "model_seconds": round(answer.model_seconds, 6),
                "model_raw": answer.model_raw, "seconds": round(elapsed, 6), "extracted": extracted,
                "top": [(candidate.branch.id, candidate.score) for candidate in answer.candidates[:5]],
            }
            if "annotations" in case:
                row["annotations"] = case["annotations"]
            if state is not None:
                row["evidence"] = state.evidence
            row["outcome"] = outcome(row)
            rows.append(row)
    wall_seconds = time.perf_counter() - started
    summary = score(rows)
    latencies = sorted(row["seconds"] for row in rows)
    calls = [row for row in rows if row["model_called"]]
    summary.update({
        "latency_p50_s": statistics.median(latencies),
        "latency_p95_s": statistics.quantiles(latencies, n=20, method="inclusive")[18] if len(latencies) > 1
        else latencies[0],
        "wall_seconds": round(wall_seconds, 6),
        "throughput_cases_per_second": round(len(rows) / wall_seconds, 3),
        "peak_sampled_bytes": sampler.peak,
        "model_invocation_rate": len(calls) / len(rows),
        "structured_outputs_valid": sum(row["structured_valid"] is True for row in calls),
        "structured_outputs_total": len(calls),
        "correct_refusals": sum(row["outcome"] == "none" and "none" in row["expect"] for row in rows),
        "incorrect_refusals": sum(row["outcome"] == "none" and "none" not in row["expect"] for row in rows),
        "correct_clarifications": sum(row["outcome"] == "ask" and "ask" in row["expect"] for row in rows),
        "expected_clarifications": sum("ask" in row["expect"] for row in rows),
    })
    summary["structured_output_validity"] = summary["structured_outputs_valid"] / len(calls) if calls else None
    summary["annotated_metrics"] = {}
    for key in ("operation", "entity", "scope", "parameters", "target"):
        comparable = [row for row in rows if key in row.get("annotations", {}) and key in row["extracted"]]
        if key == "parameters":
            correct = sum(all(row["extracted"][key].get(name) == value for name, value in
                              row["annotations"][key].items()) for row in comparable)
        else:
            correct = sum(row["extracted"][key] == row["annotations"][key] for row in comparable)
        summary["annotated_metrics"][key] = {"correct": correct, "total": len(comparable)}
    return {"summary": summary, "rows": rows}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model")
    parser.add_argument("--checkpoint")
    parser.add_argument("--gguf-sha256")
    parser.add_argument("--parameter-count", type=int)
    parser.add_argument("--revision", help="Git revision of the code under test")
    parser.add_argument("--server-pid", type=int)
    parser.add_argument("--url", default="http://127.0.0.1:13305")
    parser.add_argument("--timeout", type=float, default=60)
    args = parser.parse_args(argv)
    if args.model and not (args.checkpoint and args.gguf_sha256 and args.parameter_count):
        parser.error("--model needs --checkpoint, --gguf-sha256 and --parameter-count")
    if args.server_pid is not None and args.server_pid < 1:
        parser.error("--server-pid must be positive")
    packs = load_packs([ROOT / "packs/home-network", ROOT / "packs/safety"])
    index = Index(packs)
    norm = Normalizer(index.vocabulary)
    report = {"revision": args.revision, "hardware": host_metadata(), "model": None, "suites": {}}
    configs = {"weighted": (Router(index), "weighted"), "progressive": (SemanticRouter(packs), "semantic")}
    model = None
    if args.model:
        model = OpenAICompatRouterModel(args.model, args.url, args.timeout)
        models_url = args.url.rstrip("/").removesuffix("/v1") + "/api/v1/models"
        with urllib.request.urlopen(models_url, timeout=args.timeout) as response:
            endpoint = verify_lemonade_checkpoint(json.load(response), args.model, args.checkpoint)
        report["model"] = {
            "id": args.model, "checkpoint": args.checkpoint, "gguf_sha256": args.gguf_sha256,
            "parameters": args.parameter_count, "endpoint_record": endpoint,
            "protocol": "Lemonade OpenAI-compatible API", "settings": {"temperature": 0, "seed": 42, "max_tokens": 32},
        }
        configs = {
            "weighted": configs["weighted"],
            "weighted_lemonade": (Router(index, model, legacy_ask_override=True), "weighted"),
            "progressive": configs["progressive"],
            "progressive_lemonade": (SemanticRouter(packs, model), "semantic"),
        }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    for path in args.cases:
        cases, digest = load_cases(path)
        suite = {"path": str(path), "sha256": digest, "configurations": {}}
        report["suites"][path.stem] = suite
        for name, (router, method) in configs.items():
            uses_model = name.endswith("_lemonade")
            if uses_model:
                warm_up(model, name)
            if method == "weighted":
                def route(text):
                    return router.route(norm(text).text)
            else:
                def route(text):
                    return router.route(text, trace=False)
            result = run_configuration(cases, route, args.server_pid if uses_model else None)
            suite["configurations"][name] = result
            summary = result["summary"]
            print(f"{path.stem:27} {name:23} {summary['correct']:3}/{summary['cases']:<3} "
                  f"false routes={summary['false_routes']:2} calls={summary['model_calls']:2} "
                  f"backend failures={summary['model_failed']}", flush=True)
            args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
