"""Incremental, pack-defined semantic routing with a bounded phrase lattice.

Each phrase arc emits typed symbols. A path advances when an emitted symbol fills one
of its roles. No overlap score can complete a path, approve a target or fill a parameter.
"""
from __future__ import annotations

import ipaddress
import re
import time
import unicodedata
from collections import defaultdict
from dataclasses import asdict, dataclass, field, replace

from czengine.handlers import HOST_IN_TEXT, PORT_IN_TEXT, extract_slots, public_host
from czengine.index import Candidate
from czengine.library import SLOT_TYPES, Branch, Pack
from czengine.normalize import STOP, edit_distance, system_dictionary
from czengine.router import Route

TOKEN = re.compile(
    r"`[^`\n]*`|\"[^\"\n]*\"|(?<!\w)'[^'\n]+'(?!\w)|https?://[^\s<>`]+"
    r"|(?<![\w:])[\da-f]*:[\da-f:.]*:[\da-f:.%]*"
    r"|(?:[a-z\d-]+\.)+(?:[a-z]{2,}|\d{1,3})(?![\w-])"
    r"|[^\W_]+(?:[-'’][^\W_]+)*|[.!?,;:/]",
    re.IGNORECASE,
)
JOINERS = {"and", "but", "then", "instead"}
PUNCTUATION = {".", "?", "!", ";", ":", ",", "/"}
BARRIERS = {".", "?", "!", ";", ",", "but"}
IP_LIKE = re.compile(r"(?:\d+\.){3,}\d+|[\da-f:.]*:[\da-f:.]*:[\da-f:.]*", re.I)
NEGATIONS = (
    "do not", "don't", "dont", "never", "not", "no", "without", "avoid", "cancel", "stop",
    "don't know", "dont know", "do not know", "not sure",
)
REFERENCE = re.compile(r"\b(?:it|that(?: one)?|those|them|same(?: one)?|this one|which one)\b")
TARGET_PREFIX = re.compile(r"\b(?:on|for|in|at|of)\s+(?:(?:my|our|the|this|that|a|an)\s+)?"
                            r"(?:(?:home|guest|local|office|wifi|wi-fi)\s+)?$")
ACTION_PREFACE = re.compile(
    r"(?:please\s+)?(?:(?:can|could|would|will) you(?: please)?\s+|"
    r"(?:i (?:ask|want|need|would like) you to|i'd like you to)\s+)?"
)
ACTION_CONDITION = re.compile(r"\b(?:after|before|until|unless|if|once|when|later|tomorrow|wait|instead of)\b")
ACTION_LATER = re.compile(r"\b(?:later|tomorrow|wait|instead)\b")
EXECUTION_BLOCK = re.compile(r"\b(?:without|never|do not|don't|dont|not actually|not really)\b")
ACTION_REQUEST = re.compile(
    r"(?:^|\b)(?:please|pls|plz|can you|could you|would you|will you|"
    r"i (?:need|want|would like|'d like)(?: you)? to|i need|i want|need to|want to|need|needs|want|wants|"
    r"how (?:do|can|would|should) i|how to|what(?:'s| is) the (?:command|way)|"
    r"is there (?:a |any )?(?:simple )?(?:command|way|tool)|"
    r"should i|go ahead and|help me)\s*$"
)
FRONTED_TOPIC_WORDS = {"on", "of", "in", "at", "for", "my", "our", "the", "this", "that", "a", "an", ","}
WRAPPER_INTENTS = {"read", "show", "help", "check", "inspect", "test", "status", "diagnose", "explain"}
QUESTION_WORDS = {"who", "what", "whats", "what's", "where", "when", "why", "which", "how"}
MAX_TOKENS = 256
MAX_INTERPRETATIONS = 12
RANK_MARGIN = 0   # how many more matched symbols the top reading needs to win outright


ACTION_HOWTO = re.compile(
    r"\b(?:how (?:do|can|would|should) i|how do you|how to|what(?:'s| is) the (?:command|way)|"
    r"is there (?:a |any )?(?:simple )?(?:command|way|tool))\b"
)


def _fold(value: str) -> str:
    return unicodedata.normalize("NFKC", value).casefold().replace("’", "'")


def _tokens(value: str) -> tuple[str, ...]:
    return tuple(_fold(match.group()) for match in TOKEN.finditer(value))


def _semantic(pack_or_branch: Pack | Branch) -> dict:
    return getattr(pack_or_branch, "semantic", None) or {}


@dataclass(frozen=True)
class Symbol:
    role: str
    value: str


@dataclass(frozen=True)
class Word:
    raw: str
    normalized: str
    start: int
    end: int
    alternatives: tuple[str, ...]


@dataclass(frozen=True)
class Phrase:
    text: str
    start: int
    end: int
    symbols: tuple[Symbol, ...] = ()
    corrected: bool = False
    inherited: bool = False


@dataclass(frozen=True)
class SemanticContext:
    branch_id: str | None = None
    domain: str | None = None
    entity: str | None = None
    target: str | None = None
    missing: tuple[str, ...] = ()
    path: int | None = None


@dataclass
class SemanticState:
    original: str
    normalized: str
    original_tokens: list[str]
    normalized_tokens: list[str]
    corrections: dict[str, str] = field(default_factory=dict)
    phrases: list[dict] = field(default_factory=list)
    transitions: list[dict] = field(default_factory=list)
    operation: str | None = None
    domain: str | None = None
    entity: str | None = None
    target: str | None = None
    parameters: dict[str, str] = field(default_factory=dict)
    negated_operations: list[str] = field(default_factory=list)
    active_paths: list[dict] = field(default_factory=list)
    rejected_paths: list[dict] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    scope: str = "uncertain"
    context: SemanticContext | None = None
    decision: str = "NONE"
    evidence: list[str] = field(default_factory=list)
    bucket: str | None = None
    model_invoked: bool = False
    structured_valid: bool | None = None
    seconds: float = 0.0
    _carry_branch: str | None = None
    _carry_path: int | None = None

    def carry(self) -> SemanticContext | None:
        if not (self.bucket or self._carry_branch) or not self.entity:
            return None
        return SemanticContext(self.bucket or self._carry_branch, self.domain, self.entity, self.target,
                               tuple(self.missing) if self._carry_branch else (), self._carry_path)


@dataclass
class SemanticRoute(Route):
    state: SemanticState | None = None
    model_error: str = ""

    @property
    def decision(self) -> str:
        return self.state.decision if self.state else "NONE"


@dataclass(frozen=True)
class Path:
    branch: Branch
    domain: str
    number: int
    requirements: tuple[tuple[str, frozenset[str]], ...]

    @property
    def complete(self) -> int:
        return (1 << len(self.requirements)) - 1

    def missing(self, mask: int) -> list[str]:
        return [role for i, (role, _) in enumerate(self.requirements) if not mask & (1 << i)]


@dataclass(frozen=True)
class Observation:
    symbol: Symbol
    start: int
    end: int
    negative: bool = False
    inherited: bool = False


@dataclass
class Cursor:
    phrases: tuple[Phrase, ...] = ()
    observations: tuple[Observation, ...] = ()
    matched: dict[int, int] = field(default_factory=dict)
    negative_until: int = -1
    coverage: int = 0
    corrections: int = 0
    phrase_count: int = 0

    @property
    def rank(self) -> tuple[int, int, int]:
        return self.coverage, -self.corrections, -self.phrase_count


@dataclass(frozen=True)
class Resolution:
    path: Path
    mask: int
    status: str
    reason: str
    missing: tuple[str, ...] = ()
    parameters: dict[str, str] = field(default_factory=dict)
    target: str | None = None
    focus: bool = False
    score: int = 0


@dataclass
class TrieNode:
    children: dict[str, TrieNode] = field(default_factory=dict)
    symbols: set[Symbol] = field(default_factory=set)


class SemanticRouter:
    def __init__(self, packs: list[Pack], model=None):
        self.model = model
        self.root = TrieNode()
        self.paths: list[Path] = []
        self.branch_paths: dict[tuple[str, int], Path] = {}
        self.edges: dict[Symbol, list[tuple[int, int]]] = defaultdict(list)
        self.by_id: dict[str, Branch] = {}
        self.domains: dict[str, str] = {}
        self.legacy: dict[tuple[str, ...], list[Branch]] = defaultdict(list)
        self.vocabulary: set[str] = set()
        self.hosts: dict[str, str] = {}
        self.fillers = set(STOP) | {"anyway", "umm", "um", "uh", "im", "i'm"}
        self.dictionary = system_dictionary()
        for phrase in NEGATIONS:
            self._add(phrase, Symbol("control", "neutral" if phrase.endswith(("know", "sure")) else "negate"))
        for pack in packs:
            semantic = _semantic(pack)
            self.fillers.update(semantic.get("fillers", ()))
            self.hosts.update({str(name).lower(): str(host).lower() for name, host in semantic.get("hosts", {}).items()})
            for phrase in semantic.get("alternatives", ("or",)):
                self._add(phrase, Symbol("control", "alternative"))
            for role, symbols in semantic.get("lexicon", {}).items():
                for symbol, phrases in symbols.items():
                    for phrase in phrases:
                        self._add(phrase, Symbol(role, symbol))
            for branch in pack.branches:
                self._compile_branch(branch, pack.domain or pack.name)
        self.intents = {symbol.value for symbol in self.edges if symbol.role == "intent"}
        self.vocabulary.update(self.hosts)
        self._spell_cache: dict[str, tuple[str, ...]] = {}
        self._spell_by_length: dict[int, list[str]] = defaultdict(list)
        for word in sorted(self.vocabulary | self.fillers):
            if word.isalpha():
                self._spell_by_length[len(word)].append(word)

    def _add(self, phrase: str, symbol: Symbol) -> None:
        node = self.root
        for word in _tokens(phrase):
            self.vocabulary.add(word)
            node = node.children.setdefault(word, TrieNode())
        if node is not self.root:
            node.symbols.add(symbol)

    def _compile_branch(self, branch: Branch, domain: str) -> None:
        self.by_id[branch.id] = branch
        self.domains[branch.id] = domain
        paths = _semantic(branch).get("paths", [])
        for number, roles in enumerate(paths):
            requirements = tuple((role, frozenset(values)) for role, values in roles.items())
            index = len(self.paths)
            path = Path(branch, domain, number, requirements)
            self.paths.append(path)
            self.branch_paths[branch.id, number] = path
            for i, (role, values) in enumerate(requirements):
                for value in values:
                    self.edges[Symbol(role, value)].append((index, 1 << i))
        if not paths and branch.kind == "answer":
            for pattern in branch.patterns:
                signature = self._signature(_tokens(pattern))
                if signature and branch not in self.legacy[signature]:
                    self.legacy[signature].append(branch)

    def _signature(self, tokens: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(word for word in tokens if word not in self.fillers and word not in PUNCTUATION)

    def _spelling(self, word: str) -> tuple[str, ...]:
        if word in self.vocabulary or word in self.fillers or word in self.dictionary or not word.isalpha():
            return (word,)
        if len(word) < 3 or len(word) > 32:
            return (word,)
        if word not in self._spell_cache:
            length = len(word)
            candidates = [candidate for n in range(length - 1, length + 2)
                          for candidate in self._spell_by_length[n]
                          if (length > 3 or sorted(candidate) == sorted(word))
                          and edit_distance(candidate, word, 1) == 1]
            # Keep every equally near domain term as an alternative reading; the parse decides.
            if len(self._spell_cache) >= 2048:
                self._spell_cache.clear()
            self._spell_cache[word] = tuple([word, *sorted(candidates)]) if candidates else (word,)
        return self._spell_cache[word]

    def _words(self, text: str) -> list[Word]:
        words = []
        for match in TOKEN.finditer(text):
            word = _fold(match.group())
            words.append(Word(match.group(), word, match.start(), match.end(), self._spelling(word)))
            if len(words) > MAX_TOKENS:
                break
        return words

    def _phrases(self, words: list[Word], text: str, start: int) -> list[Phrase]:
        frontier = [(self.root, False)]
        phrases = []
        for i in range(start, len(words)):
            word = words[i]
            frontier = [(node.children[variant], changed or variant != word.normalized)
                        for node, changed in frontier for variant in word.alternatives if variant in node.children]
            if not frontier:
                break
            for node, corrected in frontier:
                if node.symbols:
                    symbols = tuple(sorted(node.symbols, key=lambda symbol: (symbol.role, symbol.value)))
                    phrases.append(Phrase(text[words[start].start:word.end], start, i + 1, symbols, corrected))
        word = words[start]
        dynamic = self._dynamic_symbol(word.normalized)
        if dynamic:
            phrases.append(Phrase(word.raw, start, start + 1, dynamic))
        if not phrases:
            phrases.append(Phrase(word.raw, start, start + 1))
        return phrases

    def _dynamic_symbol(self, word: str) -> tuple[Symbol, ...]:
        value = word.rstrip(".,?!")
        alias = self.hosts.get(value)
        if alias:
            return Symbol("entity", "host"), Symbol("entity", "site"), Symbol("cue", "host")
        try:
            address = ipaddress.ip_address(value)
        except ValueError:
            is_host = SLOT_TYPES["host"].fullmatch(value) and public_host(value)
            if is_host:
                return Symbol("entity", "host"), Symbol("cue", "host")
            return ()
        return ((Symbol("cue", "address"), Symbol("entity", "host"), Symbol("cue", "host"))
                if address.is_global else (Symbol("cue", "address"),))

    def _advance(self, cursor: Cursor, phrase: Phrase) -> Cursor:
        symbols = phrase.symbols
        controls = {s.value for s in symbols if s.role == "control"}
        negative_until = cursor.negative_until
        if "negate" in controls:
            negative_until = phrase.end + 4
        elif controls or _fold(phrase.text) in JOINERS | BARRIERS | {","}:
            negative_until = -1
        observations = tuple(Observation(symbol, phrase.start, phrase.end,
                                         symbol.role in {"intent", "entity", "cue", "target"}
                                         and phrase.start < negative_until,
                                         phrase.inherited) for symbol in symbols)
        matched = cursor.matched.copy() if observations else cursor.matched
        for obs in observations:
            if not obs.negative:
                for index, bit in self.edges.get(obs.symbol, ()):
                    matched[index] = matched.get(index, 0) | bit
        return Cursor(cursor.phrases + (phrase,), cursor.observations + observations, matched, negative_until,
                      cursor.coverage + (phrase.end - phrase.start if symbols else 0),
                      cursor.corrections + int(phrase.corrected), cursor.phrase_count + bool(symbols))

    def _parse(self, words: list[Word], text: str, inherited: Phrase | None) -> list[Cursor]:
        agenda: list[list[Cursor]] = [[] for _ in range(len(words) + 1)]
        initial = Cursor()
        agenda[0].append(self._advance(initial, inherited) if inherited else initial)
        for start in range(len(words)):
            phrases = self._phrases(words, text, start)
            for cursor in self._prune(agenda[start]):
                for phrase in phrases:
                    agenda[phrase.end].append(self._advance(cursor, phrase))
        return self._prune(agenda[-1])

    @staticmethod
    def _prune(cursors: list[Cursor]) -> list[Cursor]:
        kept = []
        seen = set()
        for cursor in sorted(cursors, key=lambda path: path.rank, reverse=True):
            key = frozenset(cursor.observations), cursor.negative_until
            if key not in seen:
                kept.append(cursor)
                seen.add(key)
            if len(kept) == MAX_INTERPRETATIONS:
                break
        return kept

    @staticmethod
    def _observations(cursor: Cursor, role: str) -> list[Observation]:
        return [item for item in cursor.observations if item.symbol.role == role and not item.negative]

    @staticmethod
    def _clauses(cursor: Cursor) -> tuple[dict[int, int], set[int]]:
        at: dict[int, int] = {}
        questions: set[int] = set()
        clause = 0
        beginning = 0
        roles: set[str] = set()
        for phrase in cursor.phrases:
            at[phrase.start] = clause
            surface = _fold(phrase.text)
            roles.update(symbol.role for symbol in phrase.symbols)
            if surface == "?" or surface.split(maxsplit=1)[0] in QUESTION_WORDS:
                questions.add(clause)
            fronted_topic = surface == "," and (phrase.start - beginning <= 3 or
                            phrase.start - beginning <= 8 and roles <= {"entity", "target"})
            if surface in BARRIERS and not fronted_topic:
                clause += 1
                beginning = phrase.end
                roles.clear()
        return at, questions

    def _anchors(self, cursor: Cursor, path: Path, role: str) -> list[Observation]:
        allowed = next((values for tag, values in path.requirements if tag == role), frozenset())
        return [obs for obs in self._observations(cursor, role) if obs.symbol.value in allowed]

    def _direct_action(self, path: Path, cursor: Cursor, words: list[Word], text: str) -> bool:
        topics = self._anchors(cursor, path, "entity") + self._observations(cursor, "target")
        for request in self._anchors(cursor, path, "intent"):
            before = " ".join(word.normalized for word in words[max(0, request.start - 3):request.start])
            after = " ".join(word.normalized for word in words[request.end:request.end + 5])
            if ACTION_CONDITION.search(before) or ACTION_LATER.search(after):
                continue
            prefix = [word.normalized for word in words[:request.start]]
            if ACTION_HOWTO.search(_fold(text)):
                return True
            if len(prefix) > 12:
                continue
            if not prefix or ACTION_PREFACE.fullmatch(" ".join(word for word in prefix if word != ",") + " "):
                return True
            if ACTION_REQUEST.search(" ".join(prefix)) or ACTION_REQUEST.search(" ".join(prefix[-6:])):
                return True
            if any(set(self._spelling(word)) & {"please", "pls", "plz"} for word in prefix[-3:]):
                return True
            fronted = {position for obs in topics if obs.end <= request.start and not obs.inherited
                       for position in range(obs.start, obs.end)}
            if fronted:
                remaining = " ".join(word for pos, word in enumerate(prefix)
                                     if pos not in fronted and word not in FRONTED_TOPIC_WORDS)
                if not remaining or ACTION_PREFACE.fullmatch(remaining + " ") or ACTION_REQUEST.search(remaining):
                    return True
        return False

    @staticmethod
    def _target(cursor: Cursor, text: str, words: list[Word], branch: Branch,
                at: dict[int, int], clauses: set[int]) -> tuple[str | None, bool]:
        targets = [obs for obs in cursor.observations if obs.symbol.role == "target" and not obs.negative]
        explicit = [obs for obs in targets if not obs.inherited
                    and TARGET_PREFIX.search(_fold(text[:words[obs.start].start]))]
        if clauses:
            preposed = [obs for obs in explicit if at.get(obs.start, -2) + 1 in clauses
                        and obs.end < len(words) and words[obs.end].normalized == ","
                        and not any(prior.symbol.role == "intent" and at[prior.start] == at[obs.start]
                                    for prior in cursor.observations)]
            targets = [obs for obs in targets if at.get(obs.start) in clauses or obs in preposed]
            explicit = [obs for obs in explicit if obs in targets]
        explicit_values = {obs.symbol.value for obs in explicit}
        values = explicit_values or {obs.symbol.value for obs in targets}
        allowed = set(_semantic(branch).get("targets", ())) or ({branch.scope} if branch.scope in {"computer", "router"} else set())
        if len(values) == 1:
            target = next(iter(values))
            return target, bool(allowed and target not in allowed or target == "outside")
        if not explicit_values and allowed and len(values & allowed) == 1:
            # The message mentions other devices in passing; its own target is still the branch's.
            return next(iter(values & allowed)), False
        external = values & {"outside", "other", "printer"}
        if external and allowed and external.isdisjoint(allowed):
            return sorted(external)[0], True
        compatible = values & allowed
        if len(compatible) == 1 and not explicit_values and "outside" not in values:
            return next(iter(compatible)), False
        if values:
            return None, "outside" in values or bool(allowed and values.isdisjoint(allowed))
        return None, False

    def _parameters(self, path: Path, text: str, words: list[Word], context: SemanticContext | None) -> tuple[dict, tuple]:
        values, handler_missing = extract_slots(path.branch, text)
        if "host" in handler_missing:
            aliases = {self.hosts[word.normalized.rstrip(".,?!")] for word in words
                       if word.normalized.rstrip(".,?!") in self.hosts}
            if len(aliases) == 1:
                values["host"] = next(iter(aliases))
                handler_missing = [name for name in handler_missing if name != "host"]
        required = set(_semantic(path.branch).get("required", ())) | set(handler_missing)
        if "host" in path.branch.slots.values():
            hosts = {match.group(1).lower() for match in HOST_IN_TEXT.finditer(text)}
            if len(hosts) > 1:
                for name, kind in path.branch.slots.items():
                    if kind == "host":
                        values.pop(name, None)
                        required.add(name)
        if "port" in path.branch.slots.values():
            ports = {match.group(1) or match.group(2) for match in PORT_IN_TEXT.finditer(text)}
            port_choices = re.finditer(r"\bports?\s+\d{1,5}\s+(?:or|and)\s+(\d{1,5})\b", text, re.I)
            ports.update(match.group(1) for match in port_choices)
            if len(ports) > 1:
                for name, kind in path.branch.slots.items():
                    if kind == "port":
                        values.pop(name, None)
                        required.add(name)
        resolver_path = "resolver" in required or any(role == "entity" and "dns" in names
                                                      for role, names in path.requirements)
        invalid_resolver = False
        addresses = []
        for word in words:
            value = word.normalized.rstrip(".,?!")
            try:
                address = ipaddress.ip_address(value)
            except ValueError:
                invalid_resolver |= bool(resolver_path and IP_LIKE.fullmatch(value))
                continue
            addresses.append(str(address))
        unique_addresses = list(dict.fromkeys(addresses))
        if unique_addresses:
            values["address"] = unique_addresses[0]
        if resolver_path:
            if invalid_resolver or len(unique_addresses) > 1:
                required.add("resolver")
            elif unique_addresses:
                values["resolver"] = unique_addresses[0]
        if "port" in required and context and len(words) == 1 and words[0].normalized.isascii():
            number = words[0].normalized
            if number.isdigit() and len(number) <= 5 and 1 <= int(number) <= 65535:
                values["port"] = number
        return values, tuple(sorted(required - values.keys()))

    def _resolve(self, cursor: Cursor, text: str, words: list[Word], context: SemanticContext | None) -> list[Resolution]:
        observations = [obs for obs in cursor.observations if not obs.negative]
        outside = self._observations(cursor, "outside")
        at, questions = self._clauses(cursor)
        complete_branches = {self.paths[i].branch.id for i, mask in cursor.matched.items()
                             if mask == self.paths[i].complete}
        result = []
        for index, mask in cursor.matched.items():
            path = self.paths[index]
            has_entity = any(role == "entity" for role, _ in path.requirements)
            matches = self._anchors(cursor, path, "entity" if has_entity else "cue")
            # An intent by itself has no topical grounding. Keep it visible in the trace.
            if not matches and path.missing(mask):
                result.append(Resolution(path, mask, "unanchored", "no matching entity or cue"))
                continue
            anchor_clauses = {at[obs.start] for obs in matches if not obs.inherited}
            roles_by_clause: dict[int, set[str]] = defaultdict(set)
            inherited_roles = set()
            for obs in observations:
                if any(obs.symbol.role == role and obs.symbol.value in values for role, values in path.requirements):
                    if obs.inherited:
                        inherited_roles.add(obs.symbol.role)
                    else:
                        roles_by_clause[at[obs.start]].add(obs.symbol.role)
            needed = {role for role, _ in path.requirements} - inherited_roles
            correlated_clauses = {clause for clause, roles in roles_by_clause.items() if needed <= roles}
            active_clauses = (questions & correlated_clauses) or correlated_clauses or anchor_clauses
            if len(complete_branches) == 1 and path.branch.id in complete_branches:
                # One branch has every role: its evidence may span clauses (a report often puts
                # the topic and the symptom in different clauses). Competing branches still don't.
                active_clauses = {at[obs.start] for obs in observations
                                  if any(obs.symbol.role == role and obs.symbol.value in values
                                         for role, values in path.requirements)} or active_clauses
            focus = bool(questions & active_clauses)
            scoped = [obs for obs in observations if at[obs.start] in active_clauses or obs.inherited]
            target, out_of_scope = self._target(cursor, text, words, path.branch, at, active_clauses)
            configured = _semantic(path.branch)
            excluded = set(configured.get("exclude", ())) & {obs.symbol.value for obs in scoped}
            contextual = set(configured.get("context", ()))
            if any(at[obs.start] in active_clauses for obs in outside) or out_of_scope:
                status, reason = "excluded", "unsupported target" if out_of_scope else "outside domain"
            elif excluded:
                status, reason = "excluded", "excluded evidence: " + ", ".join(sorted(excluded))
            elif path.branch.kind == "action" and (EXECUTION_BLOCK.search(_fold(text)) or any(
                    obs.negative and obs.symbol.role == "intent" and obs.symbol.value in
                    {symbol.value for role, values in path.requirements if role == "intent" for symbol in [Symbol(role, v) for v in values]}
                    for obs in cursor.observations)):
                status, reason = "excluded", "a negated operation prevents automatic action proposal"
            elif path.branch.kind == "action" and any(obs.inherited for obs in observations):
                status, reason = "excluded", "an action requires an explicit entity in this request"
            elif mask != path.complete:
                status, reason = "partial", "required semantic roles are missing"
            elif path.branch.kind == "action" and not self._direct_action(path, cursor, words, text):
                status, reason = "partial", "an action requires a direct request to perform it"
            elif path.branch.kind == "action" and not path.branch.slots and (
                HOST_IN_TEXT.search(text) or any(
                    obs.symbol in {Symbol("cue", "address"), Symbol("entity", "host")} for obs in cursor.observations)
            ):
                status, reason = "partial", "this local action does not accept a host or address"
            elif contextual and (context is None or not all(getattr(context, key.replace("-", "_"), None)
                                                             for key in contextual)):
                status, reason = "partial", "required conversation context is missing"
            else:
                values, missing = self._parameters(path, text, words, context)
                score = self._evidence(cursor, path, at, active_clauses)
                if not missing:
                    result.append(Resolution(path, mask, "complete", "all guards passed", (), values, target, focus, score))
                    continue
                result.append(Resolution(path, mask, "missing", "required parameters are missing", missing,
                                         values, target, focus, score))
                continue
            result.append(Resolution(path, mask, status, reason, tuple(path.missing(mask)), target=target, focus=focus))
        return result

    @staticmethod
    def _evidence(cursor: Cursor, path: Path, at: dict[int, int], clauses: set[int]) -> int:
        """Distinct semantic symbols this reading actually consumed in its own clauses."""
        return sum(1 for obs in cursor.observations if not obs.negative and (not clauses or at[obs.start] in clauses)
                   and any(obs.symbol.role == role and obs.symbol.value in values
                           for role, values in path.requirements))

    def _hint_context(self, text: str, words: list[Word], context: SemanticContext | None) -> Phrase | None:
        if not context or not context.entity:
            return None
        explicit = any(any(symbol.role == "entity" for symbol in phrase.symbols)
                       for start in range(len(words)) for phrase in self._phrases(words, text, start))
        if not (REFERENCE.search(_fold(text)) and not explicit or self._parameter_reply(words, context)):
            return None
        symbols = (Symbol("entity", context.entity),)
        if context.target:
            symbols += (Symbol("target", context.target),)
        return Phrase("conversation context", 0, 0, symbols, inherited=True)

    @staticmethod
    def _parameter_reply(words: list[Word], context: SemanticContext) -> dict[str, str]:
        parameter_words = [word.normalized for word in words if word.normalized not in PUNCTUATION]
        bare = parameter_words[0] if len(parameter_words) == 1 else ""
        if context.missing == ("host",) and SLOT_TYPES["host"].fullmatch(bare) and public_host(bare):
            return {"host": bare}
        if context.missing == ("port",) and bare.isascii() and bare.isdigit() and len(bare) <= 5 and 1 <= int(bare) <= 65535:
            return {"port": bare}
        return {}

    def _continue(self, words: list[Word], context: SemanticContext | None) -> Resolution | None:
        if not context or not context.branch_id or context.path is None:
            return None
        path = self.branch_paths.get((context.branch_id, context.path))
        values = self._parameter_reply(words, context)
        if not path or not values or not values.keys() <= path.branch.slots.keys() or path.branch.kind == "action":
            return None
        return Resolution(path, path.complete, "complete", "validated parameter supplied for the preceding clarification",
                          parameters=values, target=context.target, focus=True)

    def _explicit_alternative(self, cursor: Cursor) -> bool:
        at, _ = self._clauses(cursor)
        alternatives = {o.start: False for o in self._observations(cursor, "control") if o.symbol.value == "alternative"}
        alternatives.update({phrase.start: True for phrase in cursor.phrases if _fold(phrase.text) in {"and", "then"}})
        for point, conjunction in alternatives.items():
            sides = [{"entity": set(), "intent": set(), "target": set()} for _ in range(2)]
            for obs in cursor.observations:
                if obs.negative or obs.symbol.role not in sides[0]:
                    continue
                if at[obs.start] != at[point] or not point - 8 <= obs.start <= point + 5:
                    continue
                sides[int(obs.start > point)][obs.symbol.role].add(obs.symbol.value)
            left, right = sides
            topical = (lambda side: side["entity"] | side["target"])
            # Two different operations, each grounded in its own topic: a real choice.
            if left["intent"] and right["intent"] and topical(left) and topical(right) \
                    and left["intent"].isdisjoint(right["intent"]):
                return True
            if conjunction:
                continue
            # Two different targets for one request ("on my computer or my phone").
            if left["target"] and right["target"] and (left["intent"] or right["intent"]) \
                    and left["target"].isdisjoint(right["target"]):
                return True
        return False

    def _legacy_resolutions(self, cursor: Cursor, words: list[Word], text: str) -> list[Resolution]:
        if not self.legacy or any(obs.negative or obs.symbol.role in {"outside", "control"} for obs in cursor.observations):
            return []
        signature = self._signature(tuple(word.normalized for word in words))
        candidates = self.legacy.get(signature, ())
        results = []
        for branch in candidates:
            target, excluded = self._target(cursor, text, words, branch, {}, set())
            if not excluded:
                path = Path(branch, self.domains[branch.id], 0, ())
                results.append(Resolution(path, 0, "complete", "legacy non-executable phrase matched", target=target))
        return results

    @staticmethod
    def _representative(resolutions: list[Resolution]) -> list[Resolution]:
        status = {"complete": 4, "missing": 3, "partial": 2, "excluded": 1, "unanchored": 0}
        best: dict[str, Resolution] = {}
        for resolution in resolutions:
            existing = best.get(resolution.path.branch.id)
            rank = status[resolution.status], resolution.focus, resolution.mask.bit_count(), len(resolution.path.requirements)
            if not existing or rank > (status[existing.status], existing.focus, existing.mask.bit_count(), len(existing.path.requirements)):
                best[resolution.path.branch.id] = resolution
        return sorted(best.values(), key=lambda item: (-status[item.status], -item.mask.bit_count(), item.path.branch.id))

    @staticmethod
    def _record(resolution: Resolution) -> dict:
        return {"bucket": resolution.path.branch.id, "path": resolution.path.number, "status": resolution.status,
                "missing": list(resolution.missing), "reason": resolution.reason, "target": resolution.target}

    def _trace(self, cursor: Cursor, state: SemanticState, resolved: list[Resolution]) -> None:
        state.phrases = [asdict(phrase) for phrase in cursor.phrases if phrase.symbols]
        replay = Cursor()
        for phrase in cursor.phrases:
            replay = self._advance(replay, phrase)
            if not phrase.symbols:
                continue
            previous = set(state.transitions[-1]["active"]) if state.transitions else set()
            entity_known = bool(self._observations(replay, "entity"))
            values = {self.paths[i].branch.id for i, mask in replay.matched.items()
                      if not entity_known or "entity" not in self.paths[i].missing(mask)}
            complete = sorted({self.paths[i].branch.id for i, mask in replay.matched.items()
                               if mask == self.paths[i].complete})
            events = [asdict(o) for o in replay.observations[-len(phrase.symbols):]]
            accumulated = {role: sorted({o.symbol.value for o in self._observations(replay, role)})
                           for role in ("intent", "entity", "target", "cue", "outside")}
            state.transitions.append({"phrase": phrase.text, "start": phrase.start, "end": phrase.end,
                                      "evidence": events, "active": sorted(values), "roles_complete": complete,
                                      "narrowed": sorted(previous - values), "activated": sorted(values - previous),
                                      "accumulated": accumulated})
        seen = set()
        for resolution in resolved:
            record = self._record(resolution)
            key = tuple(record[key] for key in ("bucket", "path", "status", "reason", "target"))
            if key in seen:
                continue
            seen.add(key)
            collection = state.rejected_paths if resolution.status in {"excluded", "unanchored"} else state.active_paths
            collection.append(record)
        state.rejected_paths.extend({"bucket": branch.id, "path": None, "status": "excluded",
                                     "reason": "execution requires explicit semantic paths", "missing": []}
                                    for branch in self.by_id.values()
                                    if branch.kind != "answer" and not _semantic(branch).get("paths"))

    def _record_spelling(self, cursor: Cursor, state: SemanticState) -> None:
        for phrase in cursor.phrases:
            if not phrase.corrected:
                continue
            for index in range(phrase.start, phrase.end):
                word = state.normalized_tokens[index]
                candidates = self._spelling(word)
                if len(candidates) != 2:
                    continue
                fixed = candidates[1]
                if fixed != word:
                    state.corrections[word] = fixed
                    state.normalized_tokens[index] = fixed
        state.normalized = " ".join(state.normalized_tokens)

    def _route_result(self, state: SemanticState, start: float, decided_by: str, resolutions: list[Resolution],
                      chosen: Resolution | None = None, model_choice=None, model_error: str = "") -> SemanticRoute:
        state.seconds = time.monotonic() - start
        state.bucket = chosen.path.branch.id if chosen else None
        state.decision = "ROUTE" if chosen else "ASK" if decided_by == "ask" else "NONE"
        state.model_invoked = model_choice is not None
        state.structured_valid = bool(model_choice.choice) and not model_error if model_choice is not None else None
        candidates = [Candidate(r.path.branch, r.mask.bit_count() / max(len(r.path.requirements), 1),
                                [role for i, (role, _) in enumerate(r.path.requirements) if r.mask & (1 << i)])
                      for r in resolutions if r.status in {"complete", "missing", "partial"}]
        return SemanticRoute(state.bucket, decided_by, candidates, model_choice.seconds if model_choice else 0.0,
                             model_choice.raw if model_choice else "", state.seconds, state=state,
                             model_invoked=state.model_invoked, structured_valid=state.structured_valid,
                             model_error=model_error)

    def route(self, text: str, context: SemanticContext | SemanticState | None = None, *, trace: bool = True) -> SemanticRoute:
        start = time.monotonic()
        context = context.carry() if isinstance(context, SemanticState) else context
        context = context if isinstance(context, SemanticContext) else None
        words = self._words(text)
        normalized = [word.normalized for word in words]
        state = SemanticState(text, " ".join(normalized), [word.raw for word in words], normalized, context=context)
        if len(words) > MAX_TOKENS:
            state.evidence.append(f"input exceeds the {MAX_TOKENS}-token parsing limit")
            return self._route_result(state, start, "ask", [])
        inherited = self._hint_context(text, words, context) if context else None
        cursors = self._parse(words, text, inherited)
        analyses = [(cursor, self._resolve(cursor, text, words, context)) for cursor in cursors]
        # A shorter segmentation may recover roles. It cannot erase complete lexical coverage
        # for a competing interpretation or discard a protected outside-domain assertion.
        best_coverage = cursors[0].coverage
        relevant = [(cursor, result) for cursor, result in analyses if cursor.coverage == best_coverage]
        best_cursor, resolved = max(relevant, key=lambda item: (
            any(r.status == "complete" for r in item[1]), any(r.status == "missing" for r in item[1]), item[0].rank,
        ))
        resolutions = [r for _, result in relevant for r in result]
        resumed = self._continue(words, context)
        if resumed:
            resolutions.append(resumed)
        if any(obs.negative and obs.symbol.role == "intent" or obs.symbol == Symbol("control", "negate")
               for cursor, _ in relevant for obs in cursor.observations):
            resolutions = [replace(r, status="excluded", reason="a competing interpretation contains a negated operation")
                           if r.path.branch.kind == "action" and r.status == "complete" else r for r in resolutions]
        # Alternate segmentations may add evidence, but cannot erase an explicit incompatible target.
        blocked_branches = {r.path.branch.id for r in resolutions if r.status == "excluded"
                            and r.reason in {"unsupported target", "outside domain"} and r.mask == r.path.complete}
        resolutions = [replace(r, status="excluded", reason="a competing interpretation finds incompatible scope")
                       if r.path.branch.id in blocked_branches and r.status != "excluded" else r for r in resolutions]
        all_resolved = self._representative(resolutions)
        if not all_resolved:
            all_resolved = self._representative(self._legacy_resolutions(best_cursor, words, text))
        self._record_spelling(best_cursor, state)
        if trace:
            self._trace(best_cursor, state, resolutions or all_resolved)
            alternatives = len(relevant) - 1
            if alternatives:
                state.evidence.append(f"considered {alternatives} alternate phrase segmentation(s)")
        intents = self._observations(best_cursor, "intent")
        entities = self._observations(best_cursor, "entity")
        state.operation = next((obs.symbol.value for obs in reversed(intents)
                                if obs.symbol.value not in WRAPPER_INTENTS), intents[-1].symbol.value if intents else None)
        state.entity = next((obs.symbol.value for obs in reversed(entities)
                             if obs.symbol.value != "host"), entities[-1].symbol.value if entities else None)
        state.negated_operations = sorted({obs.symbol.value for obs in best_cursor.observations
                                           if obs.negative and obs.symbol.role == "intent"})
        grounded = [r for r in all_resolved if r.status in {"complete", "missing", "partial"}]
        complete = [r for r in grounded if r.status == "complete"]
        outside = any(self._observations(cursor, "outside") for cursor, _ in relevant)
        unsupported = any(any(obs.symbol.value not in self.intents for obs in self._observations(cursor, "intent"))
                          for cursor, _ in relevant)
        ambiguous = any(self._explicit_alternative(cursor) for cursor, _ in relevant)
        target_conflict = any(resolution.status == "excluded" and resolution.reason == "unsupported target"
                              and resolution.mask == resolution.path.complete
                              for resolution in all_resolved)
        if unsupported or (outside or target_conflict) and not complete:
            state.scope = "out-of-scope"
            state.evidence.append("outside domain" if outside else "unsupported requested operation or target")
            return self._route_result(state, start, "none", [])
        if grounded:
            state.scope = "in-scope"
            state.domain = grounded[0].path.domain if len({r.path.domain for r in grounded}) == 1 else None
        if ambiguous:
            state.evidence.append("explicit alternatives require clarification")
            return self._route_result(state, start, "ask", grounded)
        focused = [r for r in grounded if r.focus and r.status in {"complete", "missing"}]
        if len(focused) == 1 and all(r.path.branch.kind != "action" for r in complete) \
                and (not complete or focused[0].score >= max(r.score for r in complete)):
            complete = [r for r in focused if r.status == "complete"]
            grounded = [*focused, *(r for r in grounded if r not in focused and r.status == "partial")]
        if len(complete) == 1:
            chosen = complete[0]
            self._apply_resolution(best_cursor, state, chosen)
            state.evidence.append(chosen.reason)
            return self._route_result(state, start, "semantic", grounded, chosen)
        if len(complete) > 1:
            actions = [r for r in complete if r.path.branch.kind == "action"]
            if len(actions) == 1:
                # A directly requested, fully validated action outranks read-only readings.
                chosen = actions[0]
                self._apply_resolution(best_cursor, state, chosen)
                state.evidence.append(chosen.reason)
                return self._route_result(state, start, "semantic", grounded, chosen)
            ranked = sorted(complete, key=lambda r: (r.score, len(r.path.requirements)), reverse=True)
            if ranked[0].score - ranked[1].score > RANK_MARGIN:
                chosen = ranked[0]
                state.evidence.append("strongest grounded reading: " + chosen.reason)
                self._apply_resolution(best_cursor, state, chosen)
                return self._route_result(state, start, "semantic", grounded, chosen)
            # Ask the model only about independently admissible read-only paths that
            # share an entity or several paths grounded in the explicit question.
            entity_sets = [{obs.symbol.value for obs in self._anchors(best_cursor, r.path, "entity")} for r in complete]
            same_domain = len({r.path.domain for r in complete}) == 1
            focused_question = same_domain and all(r.focus for r in complete)
            if self.model is not None and len(complete) <= 3 and all(r.path.branch.kind != "action" for r in complete) \
                    and (set.intersection(*entity_sets) or focused_question):
                return self._model_route(state, start, best_cursor, complete)
            state.evidence.append("more than one semantic destination passed validation")
            return self._route_result(state, start, "ask", grounded)
        if grounded:
            best = grounded[0]
            named = any(r.status == "missing" or r.mask.bit_count() >= 2 for r in grounded)
            concise = sum(word.normalized not in self.fillers and word.normalized not in PUNCTUATION
                          for word in words) <= 4
            if not named and not concise:
                state.scope = "uncertain"
                state.evidence.append("known topic appeared without a grounded request")
                return self._route_result(state, start, "none", [])
            state.missing = list(best.missing)
            self._apply_resolution(best_cursor, state, best)
            needs_parameters = [r for r in grounded if r.status == "missing"]
            if len(needs_parameters) == 1 and best.path.branch.kind != "action":
                state._carry_branch = needs_parameters[0].path.branch.id
                state._carry_path = needs_parameters[0].path.number
            state.evidence.append(best.reason)
            return self._route_result(state, start, "ask", grounded)
        state.evidence.append("no grounded semantic destination")
        return self._route_result(state, start, "none", [])

    def _apply_resolution(self, cursor: Cursor, state: SemanticState, resolution: Resolution) -> None:
        state.domain = resolution.path.domain
        state.target = resolution.target
        state.parameters = resolution.parameters
        for role, attribute in (("intent", "operation"), ("entity", "entity")):
            anchors = self._anchors(cursor, resolution.path, role)
            if anchors:
                setattr(state, attribute, anchors[-1].symbol.value)

    def _model_route(self, state: SemanticState, start: float, cursor: Cursor,
                     complete: list[Resolution]) -> SemanticRoute:
        model_choice = self.model.choose(state.original, [(r.path.branch.id, r.path.branch.description) for r in complete],
                                         state.context.entity if state.context and state.context.entity else "")
        if model_choice.choice == "ask":
            state.evidence.append("model requested clarification")
            return self._route_result(state, start, "ask", complete, model_choice=model_choice)
        if model_choice.choice == "none":
            state.evidence.append("model found no applicable destination")
            return self._route_result(state, start, "none", complete, model_choice=model_choice)
        chosen = next((r for r in complete if r.path.branch.id == model_choice.choice), None)
        if chosen:
            self._apply_resolution(cursor, state, chosen)
            state.evidence.append("model selected a validated read-only destination")
            return self._route_result(state, start, "model", complete, chosen, model_choice)
        error = model_choice.error or "model returned an unauthorized choice"
        state.evidence.append(error)
        return self._route_result(state, start, "model-failed", complete, model_choice=model_choice, model_error=error)
