"""Opt-in admission policy. Never implicitly load a model or retry a failed request."""
from dataclasses import dataclass
import fcntl
import os
from pathlib import Path
import shutil


@dataclass(frozen=True)
class Host:
    ram: float  # GiB available, not installed
    vram: float
    disk: float
    load: float
    pressure: bool

    @classmethod
    def sample(cls, storage='.', vram=0):
        mem = {k.rstrip(':'): int(n) for k,n,*_ in
               (line.split() for line in Path('/proc/meminfo').read_text().splitlines())}
        swap = mem['SwapTotal'] - mem['SwapFree']
        return cls(mem['MemAvailable']/2**20, vram, shutil.disk_usage(storage).free/2**30,
                   os.getloadavg()[0]/len(os.sched_getaffinity(0)), swap > 512*1024)


@dataclass(frozen=True)
class Plan:
    tier: int
    name: str
    weights: float
    peak: float  # measured total including KV for context below
    gpu: float
    context: int
    seconds: float
    compatible: bool = True
    installed: bool = True


def pick(host, plans, tokens, complexity, *, verified=False, workflow=False, failed=-1):
    if verified and workflow and failed < 0:
        return 0
    if host.pressure or host.load >= .85 or tokens < 1 or complexity not in (1,2,3):
        return None
    candidates = [p for p in plans if p.compatible and p.installed and
                  p.tier in (1,2,3) and p.tier >= complexity and p.tier > failed and
                  p.context >= tokens and 0 < p.seconds <= 90 and
                  0 <= p.gpu <= host.vram and 0 < p.peak <= host.ram-6 and
                  0 < p.weights and (p.tier == 3 or p.weights <= p.peak+p.gpu) and
                  host.disk >= max(5, .05*p.weights)]
    return min(candidates, key=lambda p:(p.tier,p.seconds), default=None)


from .procedures import Memory


@dataclass(frozen=True)
class Reviewed:
    memory: Memory
    note: Path
    pair: tuple[str, str]
    kind: str


class ReviewRequired(RuntimeError):
    """Stop here. The approved method cannot answer the current request."""


def dispatch(plans, clients, tokens, complexity, question, options, *, evidence=None,
             failed=-1, storage='.', vram=0):
    """Read current evidence at dispatch; never silently promote a declined review."""
    if evidence is not None:
        if not isinstance(evidence, Reviewed):
            raise TypeError('pass Reviewed, not a saved decision')
        if failed >= 0:
            raise ReviewRequired('prior validation failed')
        current = evidence.memory.ask(question, evidence.note, evidence.pair, evidence.kind)
        if current['status'] != 'answered':
            raise ReviewRequired(current['status'])
        return 0, current['result']
    root=Path.home()/'.cache/cz-admission'
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (root/'run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        p=pick(Host.sample(storage,vram),plans,tokens,complexity,failed=failed)
        if not p:
            raise RuntimeError('resource or compatibility gate')
        client=clients[p.name]
        if client.name != p.name or not client.health():
            raise RuntimeError('selected backend unavailable')
        return p,client.choose(question,options)