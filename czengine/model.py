"""Structured router model clients for Ollama and OpenAI-compatible Lemonade.

Output is constrained with a JSON schema whose `choice` is an enum of the candidate branch ids
plus "none" and "ask"; anything else is treated as a failure, never as an answer.
"""
from __future__ import annotations

import http.client
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class ModelChoice:
    choice: str | None
    raw: str
    seconds: float
    error: str = ""


def router_prompt(question: str, options: list[tuple[str, str]], context: str = "") -> tuple[str, dict, list[str]]:
    ids = [o[0] for o in options]
    lines = "\n".join(f"- {oid}: {desc}" for oid, desc in options)
    prompt = (
        "You route a user's message to ONE help topic. Pick the option that best fits, even if the wording "
        "is informal, vague, or misspelled. Reply \"none\" only if the message is about something none of the "
        "options cover. Reply \"ask\" only if two options fit equally well.\n"
        + (f"Earlier topic: {context}\n" if context else "")
        + f"Message: {question}\nOptions:\n{lines}\n"
        'Return JSON: {"choice": "<option id | none | ask>"}'
    )
    schema = {"type": "object", "properties": {"choice": {"type": "string", "enum": ids + ["none", "ask"]}},
              "required": ["choice"], "additionalProperties": False}
    return prompt, schema, ids


def parse_choice(raw: str, ids: list[str], seconds: float) -> ModelChoice:
    try:
        pairs = json.loads(raw, object_pairs_hook=tuple)
    except (ValueError, TypeError, RecursionError):
        return ModelChoice(None, raw, seconds, "malformed")
    if not isinstance(pairs, tuple) or len(pairs) != 1 or pairs[0][0] != "choice":
        return ModelChoice(None, raw, seconds, "malformed")
    choice = pairs[0][1]
    if choice not in ids + ["none", "ask"]:
        return ModelChoice(None, raw, seconds, "invalid choice")
    return ModelChoice(choice, raw, seconds)


def _chat(url: str, body: dict, timeout: float, path: tuple[str | int, ...],
          ids: list[str]) -> ModelChoice:
    start = time.monotonic()
    try:
        request = urllib.request.Request(url, data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        with exc:
            return ModelChoice(None, "", time.monotonic() - start, f"transport: HTTP {exc.code}")
    except (urllib.error.URLError, OSError, http.client.HTTPException) as exc:
        return ModelChoice(None, "", time.monotonic() - start, f"transport: {exc}")
    except (ValueError, RecursionError):
        return ModelChoice(None, "", time.monotonic() - start, "malformed response")
    if not isinstance(payload, dict) or payload.get("error"):
        return ModelChoice(None, "", time.monotonic() - start, "malformed response")
    try:
        for key in path:
            payload = payload[key]
    except (KeyError, IndexError, TypeError):
        return ModelChoice(None, "", time.monotonic() - start, "malformed response")
    if not isinstance(payload, str):
        return ModelChoice(None, "", time.monotonic() - start, "malformed response")
    return parse_choice(payload, ids, time.monotonic() - start)


class OpenAICompatRouterModel:
    """OpenAI-compatible chat client using the llama.cpp JSON schema format."""

    def __init__(self, model: str, url: str, timeout: float = 60):
        self.model, self.url, self.timeout = model, url.rstrip("/"), timeout
        self.endpoint = self.url.removesuffix("/v1") + "/v1/chat/completions"

    def choose(self, question: str, options: list[tuple[str, str]], context: str = "") -> ModelChoice:
        prompt, schema, ids = router_prompt(question, options, context)
        body = {"model": self.model, "messages": [{"role": "user", "content": prompt}], "temperature": 0,
                "seed": 42, "max_tokens": 32, "response_format": {"type": "json_object", "schema": schema}}
        return _chat(self.endpoint, body, self.timeout, ("choices", 0, "message", "content"), ids)


class OllamaRouterModel:
    def __init__(self, model: str, url: str = "http://127.0.0.1:11434", timeout: float = 60):
        self.model, self.url, self.timeout = model, url.rstrip("/"), timeout

    def choose(self, question: str, options: list[tuple[str, str]], context: str = "") -> ModelChoice:
        prompt, schema, ids = router_prompt(question, options, context)
        body = {"model": self.model, "stream": False, "format": schema, "keep_alive": "30m",
                "messages": [{"role": "user", "content": prompt}],
                "options": {"temperature": 0, "seed": 42, "num_predict": 32}}
        return _chat(self.url + "/api/chat", body, self.timeout, ("message", "content"), ids)
