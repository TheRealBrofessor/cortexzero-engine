"""The CortexZero engine: input -> safety -> route -> handler -> answer, with an evidence record.

The model (if any) only routes. Everything it could affect is a branch id from a fixed set.
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from czengine.handlers import Handlers, Outcome
from czengine.index import Index
from czengine.library import Pack, load_packs
from czengine.normalize import Normalized, Normalizer
from czengine.router import Route, Router

REPLY_YES = re.compile(r"^\s*(y|yes|yeah|yep|do it|go|go ahead|ok|okay|sure|run it)\s*[.!]*\s*$", re.I)


@dataclass
class Turn:
    question: str
    cleaned: str
    corrections: dict
    route: dict
    outcome: dict | None
    label: str                     # ✓ checked/done · 📖 answer · ⚠ safety · ∅ not in library
    answer: str
    seconds: float
    ts: float = field(default_factory=time.time)


class Engine:
    def __init__(self, packs: list[Pack], model=None, evidence: Path | None = None, runner=None,
                 index: Index | None = None, online=None, routing: str = "weighted"):
        self.packs = packs
        self.index = index or Index(packs)
        self.normalize = Normalizer(self.index.vocabulary)
        if routing == "semantic":
            from czengine.semantic import SemanticRouter
            self.router = SemanticRouter(packs, model)
        elif routing == "weighted":
            self.router = Router(self.index, model)
        else:
            raise ValueError(f"unknown router {routing!r}")
        self.routing = routing
        self.handlers = Handlers(runner, online)
        self.safety = [r for p in packs for r in p.safety]
        self.by_id = {b.id: b for b in self.index.branches}
        self.pack_of = {p.name: p for p in packs}
        self.evidence = evidence
        self.last_branch: str | None = None
        self.semantic_context = None
        self.pending: tuple[str, str, dict | None] | None = None

    @classmethod
    def from_dirs(cls, dirs: list[Path], compiled: Path | None = None, **kw) -> "Engine":
        """Load authoritative YAML packs and reuse a current suggestion index when one exists."""
        if compiled is not None:
            from czengine.compiled import load_compiled
            hit = load_compiled(dirs, compiled)
            if hit:
                packs, index = hit
                eng = cls(packs, index=index, **kw)
                eng.compiled = True
                return eng
        eng = cls(load_packs(dirs), **kw)
        eng.compiled = False
        return eng

    def suggest(self, partial: str, k: int = 3) -> list[str]:
        return [c.branch.title for c in self.index.search(partial, k=k, prefix=True)]

    def safety_rule(self, question: str):
        return next((rule for rule in self.safety if rule.pattern.search(question)), None)

    def _route(self, question: str) -> tuple[Normalized, Route, dict]:
        if self.routing == "semantic":
            route = self.router.route(question, context=self.semantic_context)
            state = route.state
            norm = Normalized(question, state.normalized, [], corrections=getattr(state, "corrections", {}))
        else:
            norm = self.normalize(question)
            context = self.by_id[self.last_branch].title if self.last_branch else ""
            route = self.router.route(norm.text, context=context)
            state = None
        if route.model_invoked and route.branch_id and self.by_id[route.branch_id].kind == "action":
            route.branch_id = None
            route.decided_by = "ask"
            if state is not None:
                state.decision = "ASK"
                state.bucket = None
                state.evidence.append("An action needs an independently validated semantic path.")
        rd = {"branch_id": route.branch_id, "decided_by": route.decided_by,
              "decision": "ROUTE" if route.branch_id else "ASK" if route.decided_by == "ask" else "NONE",
              "candidates": [(c.branch.id, c.score) for c in route.candidates[:3]],
              "model_invoked": route.model_invoked, "structured_valid": route.structured_valid,
              "model_seconds": round(route.model_seconds, 6), "model_raw": route.model_raw}
        if state is not None:
            rd["state"] = asdict(state)
        return norm, route, rd

    def inspect(self, question: str) -> dict:
        """Return routing evidence without running a handler or advancing the conversation."""
        started = time.monotonic()
        rule = self.safety_rule(question)
        if rule:
            route = {"decision": "NONE", "decided_by": "safety", "rule": rule.id,
                     "branch_id": None, "model_invoked": False}
        else:
            _, _, route = self._route(question)
        return {"question": question, **route, "seconds": round(time.monotonic() - started, 6)}

    def ask(self, question: str) -> Turn:
        t0 = time.monotonic()
        pending, self.pending = self.pending, None   # consent is good for the very next turn only
        rule = self.safety_rule(question)
        if rule:
            self.semantic_context = None
            return self._log(Turn(question, question, {}, {"decided_by": "safety", "rule": rule.id},
                                  None, "⚠ safety", rule.response.strip(), time.monotonic() - t0))
        if pending and REPLY_YES.match(question):
            bid, orig, parameters = pending
            out = self.handlers.handle(self.by_id[bid], orig, consent=True, parameters=parameters)
            return self._finish(question, self.normalize(question), {"decided_by": "consent", "branch_id": bid},
                                out, t0)
        norm, route, rd = self._route(question)
        state = getattr(route, "state", None)
        if route.branch_id is None:
            self.semantic_context = state.carry() if state is not None and route.decided_by == "ask" else None
            if route.decided_by == "ask":
                missing = [p for p in getattr(state, "missing", []) if p in {"host", "port", "resolver"}]
                if missing:
                    msg = f"I need a value for {', '.join(missing)}. Can you provide it?"
                elif route.candidates:
                    opts = "; ".join(c.branch.title for c in route.candidates[:3])
                    msg = f"Can you say a bit more? Did you mean: {opts}?"
                else:
                    msg = "Can you say more about what you want to do and which device you mean?"
            elif route.decided_by == "model-failed":
                msg = "The local model could not resolve this request. Can you rephrase it?"
            else:
                msg = "That's not in my library yet. I won't guess. (Logged so it can be added.)"
            label = {"ask": "? needs more information", "model-failed": "⚠ model unavailable"}.get(
                route.decided_by, "∅ not in library")
            return self._log(Turn(question, norm.text, norm.corrections, rd, None, label,
                                  msg, time.monotonic() - t0))
        branch = self.by_id[route.branch_id]
        self.semantic_context = state.carry() if state is not None and branch.kind != "action" else None
        parameters = state.parameters if state is not None else None
        out = self.handlers.handle(branch, question, parameters=parameters)
        return self._finish(question, norm, rd, out, t0, parameters=parameters)

    def _finish(self, question, norm, rd, out: Outcome, t0, parameters=None) -> Turn:
        self.last_branch = out.branch_id
        if out.status == "needs_consent":
            self.pending = (out.branch_id, question, dict(parameters) if parameters is not None else None)
        label = {"answer": "📖 library answer", "check": "✓ checked live", "action": "✓ action"}[out.kind]
        if out.status in ("verify_failed", "error"):
            label = "⚠ not fixed"
        if out.status == "needs_consent":
            label = "? needs your OK"
        if out.status == "needs_slot":
            label = "? needs more information"
        text = out.message + ("\n" + "\n".join(f"  $ {c}" for c in out.preview) if out.preview else "")
        pack = self.pack_of.get(self.by_id[out.branch_id].pack)
        if pack and pack.safety_critical and pack.status != "reviewed":
            text += f"\n(Draft: the '{pack.name}' pack is {pack.status} — not yet reviewed by a person. Check the sources.)"
        return self._log(Turn(question, norm.text, norm.corrections, rd, asdict(out), label, text,
                              time.monotonic() - t0))

    def _log(self, turn: Turn) -> Turn:
        if self.evidence:
            self.evidence.parent.mkdir(parents=True, exist_ok=True)
            with self.evidence.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(asdict(turn), ensure_ascii=False, default=str) + "\n")
        return turn
