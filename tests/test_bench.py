"""Focused regression tests for routing benchmark scoring."""
import json
from types import SimpleNamespace
from typing import Any, cast

import pytest

from bench.run_bench import run, score
from czengine.model import ModelChoice, OllamaRouterModel, OpenAICompatRouterModel
from czengine.router import Route, Router


def row(expect, got=None, decided_by="none", category="legacy"):
    return {
        "expect": [expect],
        "got": got,
        "decided_by": decided_by,
        "seconds": 0.1,
        "category": category,
    }


def test_actual_ask_is_scored_as_ask_not_none():
    assert score([row("ask", decided_by="ask")])["accuracy"] == 1.0


def test_backend_failure_is_not_scored_as_correct_none():
    assert score([row("none", decided_by="model-failed")])["accuracy"] == 0.0


def test_backend_failure_is_not_scored_as_correct_ask():
    assert score([row("ask", decided_by="model-failed")])["accuracy"] == 0.0


def test_valid_none_and_branch_selection_keep_their_scoring_behavior():
    assert score([row("none")])["accuracy"] == 1.0
    assert score([row("net.speed", got="net.speed", decided_by="model")])["accuracy"] == 1.0


def test_run_records_outcome_category_and_rationale():
    class FakeRouter:
        def route(self, text):
            return Route(None, "ask")

    norm = lambda text: SimpleNamespace(text=text)
    case = {
        "id": "cz-a001",
        "report": "ambiguous prompt",
        "expect": ["ask"],
        "category": "ambiguous",
        "rationale": "Two readings need clarification.",
    }
    result = run(cast(Any, FakeRouter()), cast(Any, norm), [case])[0]
    assert result["outcome"] == "ask"
    assert result["category"] == "ambiguous"
    assert result["rationale"] == case["rationale"]


def test_score_reports_correct_totals_and_category_metrics():
    rows = [
        row("ask", decided_by="ask", category="ambiguous"),
        row("ask", decided_by="none", category="ambiguous"),
        row("none", category="out-of-scope"),
        row("net.speed", got="net.packet-loss", decided_by="model", category="typo-heavy"),
    ]
    result = score(rows)
    assert result["correct"] == 2 and result["cases"] == 4
    assert result["by_category"]["ambiguous"]["correct"] == 1
    assert result["by_category"]["ambiguous"]["cases"] == 2
    assert result["by_category"]["ambiguous"]["accuracy"] == 0.5
    assert result["by_category"]["out-of-scope"]["latency_mean_s"] == 0.1
    assert result["by_category"]["typo-heavy"]["false_routes"] == 1


def test_model_calls_include_index_after_ask_and_model_originated_other_device():
    cases = [{"id": "route", "report": "ambiguous", "expect": ["none"]}]
    norm = lambda text: SimpleNamespace(text=text)

    class FakeRouter:
        def __init__(self, route):
            self.route_result = route

        def route(self, text):
            return self.route_result

    routes = [
        Route("net.speed", "index-after-ask", model_seconds=0.01),
        Route(None, "other-device", model_seconds=0.01),
        Route(None, "other-device"),
    ]
    rows = []
    for route in routes:
        rows.extend(run(cast(Any, FakeRouter(route)), cast(Any, norm), cases))
    assert [r["model_called"] for r in rows] == [True, True, False]
    assert score(rows)["model_calls"] == 2
    assert score([row("net.speed", got="net.speed", decided_by="index-after-ask")])["model_calls"] == 1


def test_warm_up_rejects_a_failed_backend_request():
    from bench.run_bench import warm_up

    class BrokenModel:
        def choose(self, question, options):
            return ModelChoice(None, "", 0.01, "transport: down")

    with pytest.raises(RuntimeError, match="warm-up failed"):
        warm_up(BrokenModel(), "broken")


class FakeIndex:
    def search(self, text, k=5):
        branches = [
            SimpleNamespace(id="net.speed", title="Speed", description="Speed test"),
            SimpleNamespace(id="net.packet-loss", title="Loss", description="Packet loss"),
        ]
        return [SimpleNamespace(branch=branches[0], score=0.3),
                SimpleNamespace(branch=branches[1], score=0.2)]

    def near_miss(self, text):
        return None, 0.0


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def read(self):
        return json.dumps(self.payload).encode()


@pytest.mark.parametrize("backend", ["ollama", "openai"])
@pytest.mark.parametrize("failure", ["malformed", "timeout"])
def test_model_errors_cannot_become_correct_none(monkeypatch, backend, failure):
    if backend == "ollama":
        client = OllamaRouterModel("test-model")
        payload = {"message": {"content": "not-json"}}
    else:
        client = OpenAICompatRouterModel("test-model", "http://127.0.0.1:13305")
        payload = {"choices": [{"message": {"content": "not-json"}}]}

    def fake_urlopen(request, timeout):
        if failure == "timeout":
            raise TimeoutError("timed out")
        return FakeResponse(payload)

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    router = Router(cast(Any, FakeIndex()), client)
    cases = [{"id": "failure", "report": "ambiguous", "expect": ["none"]}]
    norm = lambda text: SimpleNamespace(text=text)
    rows = run(router, cast(Any, norm), cases)
    assert rows[0]["outcome"] == "backend-failure"
    assert score(rows)["correct"] == 0
    assert score(rows)["model_failed"] == 1
