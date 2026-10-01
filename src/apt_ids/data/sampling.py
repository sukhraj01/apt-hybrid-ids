"""Stratified sampling with an explicit rounding rule and seed-independent counts."""

from __future__ import annotations

import math
from collections.abc import Hashable
from dataclasses import dataclass
from decimal import Decimal

import numpy as np
import pandas as pd

from apt_ids.data.contract import LoaderError
from apt_ids.util.logging import get_logger
from apt_ids.util.seeding import set_seed

_log = get_logger(__name__)


@dataclass(frozen=True)
class StratifiedSample:
    """The sampled rows plus what the call decided: per-class counts and dropped classes."""

    frame: pd.DataFrame
    counts: dict[Hashable, int]
    dropped: tuple[Hashable, ...]


def round_half_up(frac: float, n: int) -> int:
    """Return ``floor(frac * n + 1/2)`` computed in exact decimal arithmetic.

    The rule is round-half-up, **not** Python's round-half-to-even. ``frac`` is taken as its
    shortest decimal ``repr`` (0.4 means exactly 4/10), so binary float error cannot move a
    value across a .5 boundary. Documented in DEV-18.
    """
    if n < 0:
        raise LoaderError(f"n must be >= 0, got {n}")
    exact = Decimal(repr(float(frac))) * n
    return math.floor(exact + Decimal("0.5"))


def stratified_sample(frame: pd.DataFrame, by: str, frac: float, seed: int) -> StratifiedSample:
    """Take exactly ``round_half_up(frac, N_c)`` rows of every class ``c`` of ``frame[by]``.

    Implements paper §3.2's per-class subsampling (``frac`` per class; Fig. 1 "Data Sampling").
    Rows are drawn without replacement. The per-class counts depend only on ``frac`` and the
    class sizes, never on ``seed``; the seed only decides *which* rows are chosen. Classes whose
    count rounds to 0 are dropped and listed in ``dropped`` (and logged). The returned rows keep
    their original order and index labels; ``frame`` is not modified.

    Raises :class:`LoaderError` for ``frac`` outside (0, 1], a missing or NaN-containing ``by``.
    """
    if isinstance(frac, bool) or not isinstance(frac, int | float) or not 0 < frac <= 1:
        raise LoaderError(f"frac must be in (0, 1], got {frac!r}")
    if by not in frame.columns:
        raise LoaderError(f"stratification column {by!r} not in frame")
    keys = frame[by]
    if keys.isna().any():
        raise LoaderError(f"stratification column {by!r} contains missing values")

    set_seed(seed)  # validates the seed and sets the process-wide fallback state
    rng = np.random.default_rng(seed)

    chosen: list[np.ndarray] = []
    counts: dict[Hashable, int] = {}
    dropped: list[Hashable] = []
    key_values = keys.to_numpy()
    for cls in sorted(pd.unique(keys), key=str):
        positions = np.flatnonzero(key_values == cls)
        k = round_half_up(frac, len(positions))
        if k == 0:
            dropped.append(cls)
            continue
        counts[cls] = k
        chosen.append(rng.choice(positions, size=k, replace=False))
    if dropped:
        _log.warning("stratified_sample dropped classes that round to 0 rows: %s", dropped)

    picked = np.sort(np.concatenate(chosen)) if chosen else np.array([], dtype=np.int64)
    return StratifiedSample(frame.iloc[picked].copy(), counts, tuple(dropped))
