"""Stratified sampling with an explicit rounding rule and seed-independent counts."""

from __future__ import annotations

import math
from collections.abc import Hashable
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal
from typing import Literal

import numpy as np
import pandas as pd

from apt_ids.data.contract import LoaderError
from apt_ids.util.logging import get_logger
from apt_ids.util.seeding import set_seed

_log = get_logger(__name__)


Rounding = Literal["half_up", "half_even"]
_ROUNDINGS = {"half_up": ROUND_HALF_UP, "half_even": ROUND_HALF_EVEN}


@dataclass(frozen=True)
class StratifiedSample:
    """The sampled rows plus what the call decided: per-cell counts and dropped cells.

    Without ``within`` the keys are class labels; with ``within`` they are ``(group, class)``.
    """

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


def round_count(frac: float, n: int, rounding: Rounding = "half_up") -> int:
    """Return ``round(frac * n)`` under ``rounding``, in exact decimal arithmetic.

    ``"half_up"`` is :func:`round_half_up`; ``"half_even"`` rounds an exact .5 tie to the even
    integer. Both read ``frac`` as its shortest decimal ``repr``, so there is no float noise.
    """
    if rounding not in _ROUNDINGS:
        raise LoaderError(f"rounding must be one of {sorted(_ROUNDINGS)}, got {rounding!r}")
    if n < 0:
        raise LoaderError(f"n must be >= 0, got {n}")
    exact = Decimal(repr(float(frac))) * n
    return int(exact.quantize(Decimal(1), rounding=_ROUNDINGS[rounding]))


def stratified_sample(
    frame: pd.DataFrame,
    by: str,
    frac: float,
    seed: int,
    *,
    within: str | None = None,
    rounding: Rounding = "half_up",
) -> StratifiedSample:
    """Take exactly ``round(frac * n)`` rows of every class of ``frame[by]``.

    Implements paper §3.2's per-class subsampling (``frac`` per class; Fig. 1 "Data Sampling").
    Rows are drawn without replacement. With ``within=None`` ``n`` is the class size. With
    ``within=col`` the count is computed separately for each ``(group, class)`` cell, where the
    group is the value of ``frame[within]`` (e.g. ``source_file``), and the chosen rows of all
    cells are concatenated in original row order (DEV-18 Amendment, decision 3).

    The counts depend only on ``frac``, the cell sizes and ``rounding``, never on ``seed``; the
    seed only decides *which* rows are chosen. Cells whose count rounds to 0 are dropped and
    listed in ``dropped`` (as ``(group, class)`` when ``within`` is set) and logged. The returned
    rows keep their original order and index labels; ``frame`` is not modified.

    ``rounding`` is ``"half_up"`` (default) or ``"half_even"``, both on exact decimal arithmetic.
    pandas ``DataFrame.sample(frac=)`` rounds with Python ``round()`` (half-even on floats), and
    the paper's implementation is unknown. The two rules coincide at ``frac=0.4`` on NSL-KDD (4n/10
    is never an exact .5, DEV-16 Amendment 3, E2) but ties ARE possible at 0.02 and 0.002
    (CIC-IDS2017, CSE-CIC-IDS2018), so M2c/M2d pre-register both rules.

    Raises :class:`LoaderError` for ``frac`` outside (0, 1], an unknown ``rounding``, and a
    missing or NaN-containing ``by`` or ``within`` column.
    """
    if rounding not in _ROUNDINGS:
        raise LoaderError(f"rounding must be one of {sorted(_ROUNDINGS)}, got {rounding!r}")
    if isinstance(frac, bool) or not isinstance(frac, int | float) or not 0 < frac <= 1:
        raise LoaderError(f"frac must be in (0, 1], got {frac!r}")
    if by not in frame.columns:
        raise LoaderError(f"stratification column {by!r} not in frame")
    keys = frame[by]
    if keys.isna().any():
        raise LoaderError(f"stratification column {by!r} contains missing values")
    if within is not None:
        if within not in frame.columns:
            raise LoaderError(f"within column {within!r} not in frame")
        if frame[within].isna().any():
            raise LoaderError(f"within column {within!r} contains missing values")

    set_seed(seed)  # validates the seed and sets the process-wide fallback state
    rng = np.random.default_rng(seed)

    chosen: list[np.ndarray] = []
    counts: dict[Hashable, int] = {}
    dropped: list[Hashable] = []
    key_values = keys.to_numpy()
    if within is None:
        cells: list[tuple[Hashable, np.ndarray]] = [
            (cls, np.flatnonzero(key_values == cls)) for cls in sorted(pd.unique(keys), key=str)
        ]
    else:
        group_values = frame[within].to_numpy()
        cells = []
        for grp in sorted(pd.unique(frame[within]), key=str):
            in_group = group_values == grp
            for cls in sorted(pd.unique(keys[in_group]), key=str):
                cells.append(((grp, cls), np.flatnonzero(in_group & (key_values == cls))))
    for cell, positions in cells:
        k = round_count(frac, len(positions), rounding)
        if k == 0:
            dropped.append(cell)
            continue
        counts[cell] = k
        chosen.append(rng.choice(positions, size=k, replace=False))
    if dropped:
        _log.warning("stratified_sample dropped cells that round to 0 rows: %s", dropped)

    picked = np.sort(np.concatenate(chosen)) if chosen else np.array([], dtype=np.int64)
    return StratifiedSample(frame.iloc[picked].copy(), counts, tuple(dropped))
