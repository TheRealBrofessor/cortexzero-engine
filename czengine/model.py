"""1B router model client (Ollama). The model may only return one of the offered choices.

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
              "required": ["choice"]}
    return prompt, schema, ids


def parse_choice(raw: str, ids: list[str], seconds: float) -> ModelChoice:
    try:
        choice = json.loads(raw).get("choice")
    except (ValueError, AttributeError):
        return ModelChoice(None, raw, seconds, "malformed")
    if choice not in ids + ["none", "ask"]:
        return ModelChoice(None, raw, seconds, "invalid choice")
    return ModelChoice(choice, raw, seconds)


class LocalBackend:
    """Explicit loopback only. Never follow redirects or change providers."""
    ports = {'inferssd': 18081, 'lemonade': 13305, 'ollama': 11434, 'light': 11434}

    def __init__(self, name, model, port=None, timeout=60):
        if name not in self.ports or not model or not 0 < timeout <= 180:
            raise ValueError('invalid provider, model or timeout')
        self.name, self.model, self.timeout = name, model, timeout
        self.port = self.ports[name] if port is None else int(port)
        if not 1 <= self.port <= 65535:
            raise ValueError('invalid port')
        self.prefix = '/api/v1' if name == 'lemonade' else '/v1'
        self.active = None
        self.stats = {}
        self.url = f'http://127.0.0.1:{self.port}{self.prefix}'

    def cancel(self):
        import socket
        c = self.active
        if c and c.sock:
            c.sock.shutdown(socket.SHUT_RDWR)
            return True
        return False

    def request(self, path, body=None):
        if self.active:
            raise RuntimeError('busy')
        start = time.monotonic()
        c = self.active = http.client.HTTPConnection('127.0.0.1', self.port, timeout=self.timeout)
        try:
            c.request('GET' if body is None else 'POST', path,
                      None if body is None else json.dumps(body), {'Content-Type':'application/json'})
            r = c.getresponse()
            if not 200 <= r.status < 300:
                raise RuntimeError(f'{self.name}: HTTP {r.status}: {r.read(300)!r}')
            raw = r.read(4194305)
            if len(raw) > 4194304:
                raise ValueError('response too large')
            return json.loads(raw or '{}')
        finally:
            c.close()
            self.active = None
            self.stats = dict(backend=self.name, model=self.model, seconds=time.monotonic()-start)

    def models(self):
        return [m['id'] for m in self.request(self.prefix+'/models')['data']]

    def health(self):
        try:
            return self.model in self.models()
        except (OSError, ValueError, RuntimeError, KeyError, http.client.HTTPException):
            return False

    def lifecycle(self, load):
        if self.name == 'inferssd':
            raise NotImplementedError('single-model server: use supervised process lifecycle')
        if self.name == 'lemonade':
            return self.request(self.prefix+('/load' if load else '/unload'), {'model_name':self.model})
        return self.request('/api/generate', dict(model=self.model, stream=False, keep_alive='30s' if load else 0))

    def generate(self, messages, max_tokens=64, **options):
        if not 1 <= max_tokens <= 512 or set(options)-{'tools','response_format','tool_choice','seed','cache_prompt'}:
            raise ValueError('generation bounds')
        if not self.health():
            raise RuntimeError(f'{self.name}: requested model unavailable')
        result = self.request(self.prefix+'/chat/completions', dict(model=self.model, messages=messages,
                              temperature=0, max_tokens=max_tokens, stream=False, **options))
        if result.get('model') != self.model:
            raise ValueError('model mismatch')
        self.stats.update(usage=result.get('usage'), timings=result.get('timings'))
        return result

    def choose(self, question, options, context=''):
        prompt, schema, ids = router_prompt(question, options, context)
        start = time.monotonic()
        try:
            r = self.generate([dict(role='user',content=prompt)],32,seed=42,
                              response_format={'type':'json_object','schema':schema})
            return parse_choice(r['choices'][0]['message']['content'], ids, time.monotonic()-start)
        except (OSError, ValueError, RuntimeError, KeyError, IndexError, TypeError, http.client.HTTPException) as e:
            return ModelChoice(None,'',time.monotonic()-start,str(e))


class OpenAICompatRouterModel:
    """Same contract against an OpenAI-compatible server (llama.cpp server, vLLM) with JSON-schema output."""

    def __init__(self, model: str, url: str, timeout: float = 60):
        self.model, self.url, self.timeout = model, url.rstrip("/"), timeout

    def choose(self, question: str, options: list[tuple[str, str]], context: str = "") -> ModelChoice:
        prompt, schema, ids = router_prompt(question, options, context)
        body = {"model": self.model, "messages": [{"role": "user", "content": prompt}], "temperature": 0,
                "seed": 42, "max_tokens": 32, "response_format": {"type": "json_object", "schema": schema}}
        t0 = time.monotonic()
        try:
            req = urllib.request.Request(self.url + "/v1/chat/completions", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                data = json.loads(r.read())
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            return ModelChoice(None, "", time.monotonic() - t0, f"transport: {e}")
        raw = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        return parse_choice(raw, ids, time.monotonic() - t0)


class OllamaRouterModel:
    def __init__(self, model: str, url: str = "http://127.0.0.1:11434", timeout: float = 60):
        self.model, self.url, self.timeout = model, url.rstrip("/"), timeout

    def choose(self, question: str, options: list[tuple[str, str]], context: str = "") -> ModelChoice:
        prompt, schema, ids = router_prompt(question, options, context)
        body = {"model": self.model, "stream": False, "format": schema, "keep_alive": "30m",
                "messages": [{"role": "user", "content": prompt}],
                "options": {"temperature": 0, "seed": 42, "num_predict": 32}}
        t0 = time.monotonic()
        try:
            req = urllib.request.Request(self.url + "/api/chat", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                data = json.loads(r.read())
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            return ModelChoice(None, "", time.monotonic() - t0, f"transport: {e}")
        return parse_choice((data.get("message") or {}).get("content", ""), ids, time.monotonic() - t0)
