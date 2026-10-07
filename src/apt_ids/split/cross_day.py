"""Day mapping, day splits and the stratified partition helpers of the M9 study (indices only).

Implements docs/DEVIATIONS.md DEV-38 items 2-4 (cross-day generalization on CIC-IDS2017). Like the
rest of ``split/`` this module sees labels, strata and day names only: it fits nothing, balances
nothing and drops no row. Indices are positional into the arrays that were passed. It depends on
``numpy`` only (no internal import).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

IntArray = npt.NDArray[np.int64]

DAYS: tuple[str, ...] = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")

# ``source_file`` stem (the loader's file name without ``.csv``, DEV-21) -> collection day
# (DEV-38 item 2).
DAY_OF_STEM: dict[str, str] = {
    "Monday-WorkingHours.pcap_ISCX": "Monday",
    "Tuesday-WorkingHours.pcap_ISCX": "Tuesday",
    "Wednesday-workingHours.pcap_ISCX": "Wednesday",
    "Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX": "Thursday",
    "Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX": "Thursday",
    "Friday-WorkingHours-Morning.pcap_ISCX": "Friday",
    "Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX": "Friday",
    "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX": "Friday",
}


@dataclass(frozen=True)
class DaySplit:
    """A cross-day split: the days whose rows train and the days whose rows test."""

    name: str
    train_days: tuple[str, ...]
    test_days: tuple[str, ...]


DAY_SPLITS: dict[str, DaySplit] = {
    "X1": DaySplit("X1", ("Monday", "Tuesday", "Wednesday"), ("Thursday", "Friday")),
    "X2": DaySplit("X2", ("Monday", "Tuesday", "Wednesday", "Thursday"), ("Friday",)),
}


def days_of(stems: Sequence[str] | npt.NDArray[np.str_]) -> npt.NDArray[np.str_]:
    """Map ``source_file`` stems to day names; an unknown stem raises ``ValueError``."""
    arr = np.asarray(stems).astype(str)
    out = np.empty(arr.shape, dtype=object)
    for stem in np.unique(arr):
        if stem not in DAY_OF_STEM:
            raise ValueError(f"unknown source_file stem {stem!r}; known: {sorted(DAY_OF_STEM)}")
        out[arr == stem] = DAY_OF_STEM[stem]
    return out.astype(str)


def day_split(
    days: Sequence[str] | npt.NDArray[np.str_], split: DaySplit
) -> tuple[IntArray, IntArray]:
    """Positional ``(train_idx, test_idx)`` of a day split, both sorted.

    A row of a day in neither list is in neither side (the named splits cover all five days);
    an empty side raises ``ValueError``.
    """
    if set(split.train_days) & set(split.test_days):
        raise ValueError(f"{split.name}: train and test days overlap")
    d = np.asarray(days).astype(str)
    train = np.flatnonzero(np.isin(d, split.train_days)).astype(np.int64)
    test = np.flatnonzero(np.isin(d, split.test_days)).astype(np.int64)
    if train.size == 0 or test.size == 0:
        raise ValueError(f"{split.name}: empty side (train {train.size}, test {test.size} rows)")
    return train, test


def round_half_up(x: float) -> int:
    """``floor(x + 1/2)`` (the rule of DEV-16 / DEV-38)."""
    return math.floor(x + 0.5)


def _strata(strata: Sequence[str] | npt.NDArray[np.str_]) -> tuple[list[str], IntArray]:
    """Sorted stratum names and, per row, the position of its stratum in that list."""
    arr = np.asarray(strata).astype(str)
    names, inverse = np.unique(arr, return_inverse=True)
    return [str(n) for n in names], np.asarray(inverse, dtype=np.int64).reshape(-1)


def stratified_partition(
    strata: Sequence[str] | npt.NDArray[np.str_], fraction: float, seed: int
) -> tuple[IntArray, IntArray]:
    """Split row positions into ``(rest, selected)`` stratum by stratum (DEV-38 item 3).

    Within each stratum (visited in sorted name order) a seeded permutation is drawn and its first
    ``round_half_up(fraction * n)`` rows are ``selected``; a stratum of one row selects none, so it
    stays in ``rest``. Both outputs are sorted, disjoint and together cover every row.
    """
    if not 0.0 < fraction < 1.0:
        raise ValueError(f"fraction must be in (0, 1), got {fraction}")
    names, inverse = _strata(strata)
    rng = np.random.default_rng(seed)
    order = np.argsort(inverse, kind="stable")
    bounds = np.searchsorted(inverse[order], np.arange(len(names) + 1))
    chosen: list[IntArray] = []
    for k in range(len(names)):
        members = order[bounds[k] : bounds[k + 1]]
        take = round_half_up(fraction * members.size)
        if take >= members.size:  # cannot happen for fraction < 1 and n >= 1, kept as a guard
            take = members.size - 1
        perm = rng.permutation(members.size)
        chosen.append(members[perm[:take]])
    selected = np.sort(np.concatenate(chosen)) if chosen else np.empty(0, dtype=np.int64)
    mask = np.zeros(inverse.size, dtype=bool)
    mask[selected] = True
    rest = np.flatnonzero(~mask).astype(np.int64)
    return rest, selected.astype(np.int64)


def stratified_subsample(
    strata: Sequence[str] | npt.NDArray[np.str_], n: int, seed: int
) -> IntArray:
    """Exactly ``min(n, N)`` row positions, proportional to the strata sizes (sorted result).

    Quotas are ``n * size / N`` rounded down, the remaining rows go to the largest fractional parts
    (ties to the earlier stratum name); inside a stratum the rows are a seeded permutation prefix.
    With ``n >= N`` every row is returned.
    """
    if n < 1:
        raise ValueError(f"n must be >= 1, got {n}")
    names, inverse = _strata(strata)
    total = inverse.size
    if n >= total:
        return np.arange(total, dtype=np.int64)
    sizes = np.bincount(inverse, minlength=len(names))
    exact = n * sizes / total
    quota = np.floor(exact).astype(np.int64)
    short = n - int(quota.sum())
    frac_order = np.argsort(-(exact - quota), kind="stable")
    quota[frac_order[:short]] += 1
    rng = np.random.default_rng(seed)
    order = np.argsort(inverse, kind="stable")
    bounds = np.searchsorted(inverse[order], np.arange(len(names) + 1))
    picks: list[IntArray] = []
    for k in range(len(names)):
        members = order[bounds[k] : bounds[k + 1]]
        perm = rng.permutation(members.size)
        picks.append(members[perm[: int(quota[k])]])
    return np.sort(np.concatenate(picks)).astype(np.int64)
