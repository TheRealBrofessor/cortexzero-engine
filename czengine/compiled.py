"""Cache the weighted suggestion index. Runtime policy and bucket data always come from YAML.

`cz compile` writes it; the engine uses it only if every source file still has the same hash,
otherwise it falls back to the YAML (and says so). The JSON is derived data, never edited by hand.
"""
from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path

from czengine.index import Index
from czengine.library import Pack, load_packs

FORMAT = 2


def source_files(dirs: list[Path]) -> list[Path]:
    files = []
    for d in dirs:
        files += [d / "pack.yaml", *sorted((d / "branches").glob("*.yaml"))]
        if (d / "near-misses.yaml").is_file():
            files.append(d / "near-misses.yaml")
    return [f for f in files if f.is_file()]


def fingerprint(dirs: list[Path]) -> dict[str, str]:
    return {str(f.resolve()): hashlib.sha256(f.read_bytes()).hexdigest() for f in source_files(dirs)}


def compile_packs(dirs: list[Path], out: Path) -> dict:
    packs = load_packs(dirs)
    index = Index(packs)
    data = {"format": FORMAT, "sources": fingerprint(dirs), "index": index.to_state()}
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=out.parent, delete=False) as handle:
        tmp = Path(handle.name)
        try:
            json.dump(data, handle, ensure_ascii=False, separators=(",", ":"))
            handle.close()
            tmp.replace(out)
        finally:
            tmp.unlink(missing_ok=True)
    return {"packs": len(packs), "branches": len(index.branches), "terms": len(index.idf), "bytes": out.stat().st_size}


def load_compiled(dirs: list[Path], path: Path) -> tuple[list[Pack], Index] | None:
    """Read current YAML packs and bind a matching cache to their branches."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("format") != FORMAT or data.get("sources") != fingerprint(dirs):
        return None
    packs = load_packs(dirs)
    try:
        return packs, Index.from_state(packs, data["index"])
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        return None
