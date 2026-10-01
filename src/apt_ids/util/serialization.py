"""Canonical serialization and config hashing for run provenance (``RESULTS.md`` rows).

This is the ONLY hashing implementation in the repo (CLAUDE.md §7). Changing the canonical form
changes every hash, so the golden test in ``tests/unit/test_serialization.py`` pins it.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import math
from collections.abc import Mapping
from pathlib import PurePath
from typing import Any


def _canonicalize(obj: object) -> Any:
    if obj is None or isinstance(obj, bool | str):
        return obj
    if isinstance(obj, int):
        return obj
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise TypeError(f"cannot canonicalize non-finite float: {obj!r}")
        return obj
    if isinstance(obj, PurePath):
        return obj.as_posix()
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {f.name: _canonicalize(getattr(obj, f.name)) for f in dataclasses.fields(obj)}
    if isinstance(obj, Mapping):
        out: dict[str, Any] = {}
        for key, value in obj.items():
            if not isinstance(key, str):
                raise TypeError(f"mapping keys must be str, got {type(key).__name__}")
            out[key] = _canonicalize(value)
        return out
    if isinstance(obj, list | tuple):
        return [_canonicalize(v) for v in obj]
    raise TypeError(f"cannot canonicalize {type(obj).__name__}")


def canonical_json(obj: object) -> str:
    """Deterministic JSON: sorted keys, no whitespace, ASCII only.

    Floats use Python's shortest round-trip ``repr`` form. Rejects NaN/inf, sets, bytes and any
    other type with ``TypeError`` — it never falls back to ``str()``.
    """
    return json.dumps(
        _canonicalize(obj),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    )


def config_hash(obj: object) -> str:
    """SHA-256 hex digest (64 chars) of ``canonical_json(obj)`` encoded as UTF-8."""
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()
