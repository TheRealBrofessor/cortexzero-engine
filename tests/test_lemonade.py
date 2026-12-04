"""Router client validation and optional integration checks against real Lemonade."""
import io
import json
import os
import urllib.error
import urllib.request

import pytest

from czengine.model import OpenAICompatRouterModel, parse_choice


OPTIONS = [("net.dns-change", "Change the DNS resolver address"),
           ("net.wifi-signal", "Check local Wi-Fi signal strength")]
IDS = [option[0] for option in OPTIONS]
QUESTION = "How can I change the DNS resolver on my computer?"


@pytest.mark.parametrize("raw", [
    '{"choice":"net.dns-change","command":"anything"}',
    '{"choice":"net.wifi-signal","choice":"net.dns-change"}',
    '{"choice":null}',
    '{"choice":["net.dns-change"]}',
    '{"choice":"unoffered.route"}',
    '[["choice","net.dns-change"]]',
])
def test_response_must_contain_exactly_one_offered_choice(raw):
    result = parse_choice(raw, IDS, 0.0)
    assert result.choice is None and result.error


@pytest.mark.parametrize("choice", ["net.dns-change", "ask", "none"])
def test_choice_and_control_outcomes_are_valid(choice):
    result = parse_choice(json.dumps({"choice": choice}), IDS, 0.0)
    assert result.choice == choice and not result.error


@pytest.mark.parametrize("payload", [
    None, [], {"choices": []}, {"choices": [None]}, {"choices": ["answer"]},
    {"choices": [{"message": []}]}, {"choices": [{"message": {"content": 1}}]},
    {"error": {"message": "model unavailable"}},
    {"error": "model unavailable", "choices": [{"message": {"content": '{"choice":"ask"}'}}]},
])
def test_malformed_response_envelope_cannot_escape_as_exception(monkeypatch, payload):
    monkeypatch.setattr(urllib.request, "urlopen",
                        lambda *args, **kwargs: io.BytesIO(json.dumps(payload).encode()))
    result = OpenAICompatRouterModel("fixture", "http://127.0.0.1:13305").choose(QUESTION, OPTIONS)
    assert result.choice is None and result.error == "malformed response"


def test_http_failure_and_timeout_allow_a_subsequent_request(monkeypatch):
    good_response = {"choices": [{"message": {"content": '{"choice":"ask"}'}}]}
    http_error = urllib.error.HTTPError("http://fixture", 503, "Unavailable", {}, io.BytesIO(b""))
    responses = iter([http_error, TimeoutError("timed out"), good_response])

    def urlopen(request, timeout):
        assert request.full_url == "http://127.0.0.1:13305/v1/chat/completions"
        assert timeout == 0.2
        schema = json.loads(request.data)["response_format"]["schema"]
        assert schema["properties"]["choice"]["enum"] == IDS + ["none", "ask"]
        assert schema["additionalProperties"] is False
        response = next(responses)
        if isinstance(response, Exception):
            raise response
        return io.BytesIO(json.dumps(response).encode())

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    client = OpenAICompatRouterModel("fixture", "http://127.0.0.1:13305/v1/", timeout=0.2)
    failed_load = client.choose(QUESTION, OPTIONS)
    assert failed_load.choice is None and failed_load.error == "transport: HTTP 503"
    timed_out = client.choose(QUESTION, OPTIONS)
    assert timed_out.choice is None and timed_out.error == "transport: timed out"
    assert client.choose(QUESTION, OPTIONS).choice == "ask"


@pytest.fixture(scope="module")
def live_lemonade():
    url = os.environ.get("CZ_TEST_LEMONADE_URL")
    name = os.environ.get("CZ_TEST_LEMONADE_MODEL")
    if not (url and name):
        pytest.skip("set CZ_TEST_LEMONADE_URL and CZ_TEST_LEMONADE_MODEL for real inference")
    return OpenAICompatRouterModel(name, url)


def test_live_lemonade_inference_has_an_offered_choice(live_lemonade):
    with urllib.request.urlopen(live_lemonade.url.removesuffix("/v1") + "/v1/health", timeout=5) as response:
        health = json.load(response)
    assert health["status"] == "ok" and health["version"]
    result = live_lemonade.choose(QUESTION, OPTIONS)
    assert result.choice == "net.dns-change", result


def test_live_invalid_model_does_not_poison_running_model(live_lemonade):
    unavailable = OpenAICompatRouterModel("user.CortexZero-Test-Unknown", live_lemonade.url, timeout=5)
    result = unavailable.choose(QUESTION, OPTIONS)
    assert result.choice is None and result.error.startswith("transport: HTTP ")
    assert live_lemonade.choose(QUESTION, OPTIONS).choice == "net.dns-change"
