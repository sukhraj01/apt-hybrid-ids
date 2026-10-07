"""Importance-ranking utilities: top-k, ranks, rank correlation, overlap, subsampling, binning.

Implements paper §5.2 (feature-importance lists, Figs 25-26) and the SHAP-versus-mutual-information
comparison of docs/DEVIATIONS.md DEV-36. Pure numerics on arrays and name lists: no plotting, no
model, no I/O. Every tie-break is stated: equal scores keep the order the names were given in.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

FloatArray = npt.NDArray[np.float64]
IntArray = npt.NDArray[np.int64]

SWARM_BINS = 60  # DEV-36: equal-width SHAP bins per feature in the committed swarm summary


@dataclass(frozen=True)
class RankedFeature:
    """One feature with its score and 1-based ordinal rank (ties: the earlier name ranks first)."""

    name: str
    score: float
    rank: int


def mean_abs(values: FloatArray) -> FloatArray:
    """Column means of ``|values|`` for an ``(n_rows, n_features)`` matrix (mean |SHAP|)."""
    if values.ndim != 2 or values.shape[0] == 0:
        raise ValueError(f"expected a non-empty 2-D matrix, got shape {values.shape}")
    out: FloatArray = np.abs(values).mean(axis=0)
    return out


def rank_features(names: Sequence[str], scores: Sequence[float]) -> tuple[RankedFeature, ...]:
    """Features sorted by descending score; equal scores keep their input order (stable)."""
    if len(names) != len(scores):
        raise ValueError(f"{len(names)} names but {len(scores)} scores")
    if len(set(names)) != len(names):
        raise ValueError("feature names must be unique")
    score_arr = np.asarray(scores, dtype=np.float64)
    order = np.argsort(-score_arr, kind="stable")
    return tuple(
        RankedFeature(names[int(i)], float(score_arr[i]), r + 1) for r, i in enumerate(order)
    )


def top_k(ranking: Sequence[RankedFeature], k: int) -> tuple[str, ...]:
    """The names of the ``k`` best-ranked features (fewer if the ranking is shorter)."""
    if k < 0:
        raise ValueError(f"k must be >= 0, got {k}")
    return tuple(f.name for f in ranking[:k])


def feature_rank(ranking: Sequence[RankedFeature], name: str | None) -> RankedFeature | None:
    """The entry of ``name``, or ``None`` when it is absent (or ``name`` is ``None``)."""
    if name is None:
        return None
    for f in ranking:
        if f.name == name:
            return f
    return None


def average_ranks(x: Sequence[float] | FloatArray) -> FloatArray:
    """1-based ranks in ascending order of ``x``; tied values share the mean of their ranks."""
    a = np.asarray(x, dtype=np.float64)
    order = np.argsort(a, kind="stable")
    ranks = np.empty(len(a), dtype=np.float64)
    i = 0
    while i < len(a):
        j = i
        while j + 1 < len(a) and a[order[j + 1]] == a[order[i]]:
            j += 1
        ranks[order[i : j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return ranks


def spearman(a: Sequence[float] | FloatArray, b: Sequence[float] | FloatArray) -> float | None:
    """Spearman rank correlation (Pearson on average ranks); ``None`` if undefined.

    Undefined means fewer than two pairs or one side constant (zero rank variance).
    """
    x, y = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    if x.shape != y.shape or x.ndim != 1:
        raise ValueError(f"need two 1-D arrays of equal length, got {x.shape} and {y.shape}")
    if len(x) < 2:
        return None
    rx, ry = average_ranks(x) - (len(x) + 1) / 2.0, average_ranks(y) - (len(x) + 1) / 2.0
    denom = float(np.sqrt((rx * rx).sum() * (ry * ry).sum()))
    if denom == 0.0:
        return None
    return float((rx * ry).sum() / denom)


@dataclass(frozen=True)
class RankAgreement:
    """Spearman correlation of two score maps over the names both hold (``n`` of them)."""

    n: int
    spearman: float | None


def compare_rankings(first: Mapping[str, float], second: Mapping[str, float]) -> RankAgreement:
    """Spearman correlation of two feature-score maps over their common names, in ``first``'s order.

    Used for mean |SHAP| against the mutual-information score of the same unit (DEV-36); the
    scores, not the ordinal ranks, are ranked, so ties are handled by average ranks.
    """
    common = [n for n in first if n in second]
    return RankAgreement(
        len(common), spearman([first[n] for n in common], [second[n] for n in common])
    )


def top_overlap(first: Sequence[str], second: Sequence[str], k: int) -> int:
    """How many names the first ``k`` entries of the two lists share."""
    return len(set(first[:k]) & set(second[:k]))


def subsample_indices(n_rows: int, size: int, seed: int) -> IntArray:
    """Sorted positions of a seeded subsample without replacement (all rows if ``n_rows <= size``).

    A function of ``(n_rows, size, seed)`` only, so every model of a unit explains the same rows.
    """
    if n_rows < 0 or size < 1:
        raise ValueError(f"need n_rows >= 0 and size >= 1, got {n_rows}, {size}")
    if n_rows <= size:
        return np.arange(n_rows, dtype=np.int64)
    rng = np.random.default_rng(seed)
    return np.sort(rng.choice(n_rows, size=size, replace=False)).astype(np.int64)


def value_percentiles(column: Sequence[float] | FloatArray) -> FloatArray:
    """Within-column percentile of each value in ``(0, 1]``: average rank divided by ``n``."""
    a = np.asarray(column, dtype=np.float64)
    if len(a) == 0:
        return a
    out: FloatArray = average_ranks(a) / len(a)
    return out


@dataclass(frozen=True)
class BinnedColumn:
    """A histogram of one feature's SHAP values for the committed swarm summary (DEV-36).

    ``edges`` has ``len(counts) + 1`` entries; ``mean_pct[i]`` is the mean within-feature value
    percentile of the rows in bin ``i`` (``None`` for an empty bin).
    """

    edges: tuple[float, ...]
    counts: tuple[int, ...]
    mean_pct: tuple[float | None, ...]


def bin_column(
    shap_values: FloatArray, value_pct: FloatArray, n_bins: int = SWARM_BINS
) -> BinnedColumn:
    """Equal-width bins over ``[min, max]`` of the SHAP values; the last bin is closed on the right.

    A column with one distinct SHAP value gets a single bin.
    """
    if shap_values.shape != value_pct.shape or shap_values.ndim != 1 or len(shap_values) == 0:
        raise ValueError("need two non-empty 1-D arrays of equal length")
    if n_bins < 1:
        raise ValueError(f"n_bins must be >= 1, got {n_bins}")
    lo, hi = float(shap_values.min()), float(shap_values.max())
    if lo == hi:
        return BinnedColumn((lo, hi), (len(shap_values),), (float(value_pct.mean()),))
    edges = np.linspace(lo, hi, n_bins + 1)
    idx = np.minimum(np.searchsorted(edges, shap_values, side="right") - 1, n_bins - 1)
    counts = np.bincount(idx, minlength=n_bins)
    sums = np.bincount(idx, weights=value_pct, minlength=n_bins)
    mean = tuple(float(s / c) if c else None for s, c in zip(sums, counts, strict=True))
    return BinnedColumn(tuple(float(e) for e in edges), tuple(int(c) for c in counts), mean)
