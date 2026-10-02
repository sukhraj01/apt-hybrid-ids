"""Train/test index splitters for ``paper_mode`` and ``honest_mode`` (indices only).

Implements paper Fig. 1, "Data Splitting (Train and Test)" stage, in its two evaluation modes
(CLAUDE.md §4b; docs/DEVIATIONS.md DEV-01, DEV-02, DEV-13, DEV-24, DEV-25).

Both helpers see labels only. They never touch features, never balance, never fit anything and
never drop a row: the run order (row filters -> SMOTETomek -> split in ``paper_mode``; row filters
-> split -> per-fold fit in ``honest_mode``) belongs to ``bench/harness.py`` (ARCHITECTURE D1, D4).
Indices are *positional* (0..n-1 into the frame or matrix whose labels were passed), so the caller
selects rows with ``iloc``. This module depends on ``util`` only.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
from sklearn.model_selection import StratifiedKFold, train_test_split

from apt_ids.util.logging import get_logger

_log = get_logger(__name__)

Labels = Sequence[int] | npt.NDArray[np.integer]


@dataclass(frozen=True)
class SplitResult:
    """One train/test split, recordable in a run log.

    ``train_idx`` / ``test_idx`` are sorted positional indices, disjoint, together covering every
    row. ``fold`` is the 0-based fold number in ``honest_mode`` and ``None`` for the single
    ``paper_mode`` split. ``class_counts_*`` map each label to its row count on that side.
    """

    mode: str
    seed: int
    fold: int | None
    train_idx: npt.NDArray[np.int64]
    test_idx: npt.NDArray[np.int64]
    class_counts_train: dict[int, int]
    class_counts_test: dict[int, int]

    @property
    def n_train(self) -> int:
        return int(self.train_idx.size)

    @property
    def n_test(self) -> int:
        return int(self.test_idx.size)

    def summary(self) -> dict[str, object]:
        """JSON-ready record (sizes and class counts, not the index arrays)."""
        return {
            "mode": self.mode,
            "seed": self.seed,
            "fold": self.fold,
            "n_train": self.n_train,
            "n_test": self.n_test,
            "class_counts_train": {str(k): v for k, v in self.class_counts_train.items()},
            "class_counts_test": {str(k): v for k, v in self.class_counts_test.items()},
        }


def _as_labels(y: Labels) -> npt.NDArray[np.int64]:
    arr = np.asarray(y)
    if arr.ndim != 1:
        raise ValueError(f"y must be one-dimensional, got shape {arr.shape}")
    if arr.size and not np.issubdtype(arr.dtype, np.integer):
        raise ValueError(f"y must hold integer class labels, got dtype {arr.dtype}")
    return arr.astype(np.int64)


def _counts(y: npt.NDArray[np.int64], idx: npt.NDArray[np.int64]) -> dict[int, int]:
    values, counts = np.unique(y[idx], return_counts=True)
    return {int(v): int(c) for v, c in zip(values, counts, strict=True)}


def _result(
    mode: str,
    seed: int,
    fold: int | None,
    y: npt.NDArray[np.int64],
    train: npt.NDArray[np.int64],
    test: npt.NDArray[np.int64],
) -> SplitResult:
    train = np.sort(train).astype(np.int64)
    test = np.sort(test).astype(np.int64)
    return SplitResult(mode, seed, fold, train, test, _counts(y, train), _counts(y, test))


def paper_mode_split(y: Labels, seed: int, test_size: float = 0.3) -> SplitResult:
    """The paper's single 70:30 split: shuffled, **unstratified**, seeded (DEV-24).

    ``y`` are the labels of the S3 frame (already row-filtered and SMOTETomek-balanced by the
    caller, DEV-01). ``test_size=0.3`` follows scikit-learn's ``train_test_split``, so the test set
    has ``ceil(0.3 * n)`` rows (DEV-10). Nothing is filtered, balanced or fitted here. Implements
    paper Fig. 1, "Data Splitting" stage, ``paper_mode``.
    """
    labels = _as_labels(y)
    if not 0.0 < test_size < 1.0:
        raise ValueError(f"test_size must be in (0, 1), got {test_size}")
    if labels.size < 2:
        raise ValueError(f"need at least 2 rows to split, got {labels.size}")
    train, test = train_test_split(
        np.arange(labels.size, dtype=np.int64),
        test_size=test_size,
        shuffle=True,
        stratify=None,
        random_state=seed,
    )
    res = _result("paper", seed, None, labels, train, test)
    _log.info("paper_mode_split: train %d, test %d (seed %d)", res.n_train, res.n_test, seed)
    return res


def honest_mode_folds(y: Labels, seed: int, k: int = 5) -> Iterator[SplitResult]:
    """Stratified ``k``-fold splits of the cleaned (S2) rows, one :class:`SplitResult` per fold.

    DEV-25 records the design. ``y`` are the labels of the **unbalanced** cleaned data: no
    balancing happens before the split and every test fold keeps the natural class distribution.
    Each row is in exactly one test fold. Deterministic given ``seed`` (shuffled
    ``StratifiedKFold``); loop over seeds for repeated CV (DEV-13).

    Caller contract (this function neither fits nor resamples anything): per fold, fit the one-hot
    encoder, Pearson filter, MI selector and scaler on ``train_idx`` rows only; apply SMOTETomek, if
    used, to ``train_idx`` rows only; transform and score ``test_idx`` rows with the fitted state
    and never resample them. Implements paper Fig. 1, "Data Splitting" stage, ``honest_mode``.
    """
    labels = _as_labels(y)
    if k < 2:
        raise ValueError(f"k must be at least 2, got {k}")
    if labels.size:
        smallest = int(np.unique(labels, return_counts=True)[1].min())
        if smallest < k:
            raise ValueError(f"the smallest class has {smallest} rows, fewer than k={k} folds")
    else:
        raise ValueError("y is empty")
    skf = StratifiedKFold(n_splits=k, shuffle=True, random_state=seed)
    for fold, (train, test) in enumerate(skf.split(np.zeros(labels.size), labels)):
        yield _result("honest", seed, fold, labels, train, test)
