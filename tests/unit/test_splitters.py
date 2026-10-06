"""Splitters (paper_mode_split, honest_mode_folds) and the split-side leakage invariants (D6)."""

from __future__ import annotations

import inspect
import math
from typing import Self

import numpy as np
import pandas as pd
import pytest

from apt_ids.balance.smote_tomek import smote_tomek
from apt_ids.data.contract import LoadedDataset
from apt_ids.preprocess.features import Standardizer
from apt_ids.preprocess.rows import clean_rows
from apt_ids.split import SplitResult, honest_mode_folds, paper_mode_split


def _y(n_neg: int = 70, n_pos: int = 30, seed: int = 0) -> np.ndarray:
    y = np.array([0] * n_neg + [1] * n_pos, dtype=np.int64)
    np.random.default_rng(seed).shuffle(y)
    return y


def _check_partition(res: SplitResult, n: int) -> None:
    assert np.intersect1d(res.train_idx, res.test_idx).size == 0
    assert np.array_equal(np.sort(np.concatenate([res.train_idx, res.test_idx])), np.arange(n))


# ------------------------------------------------------------------------ paper_mode_split
@pytest.mark.parametrize("n", [2, 3, 10, 99, 100, 101, 1000])
def test_paper_split_disjoint_exhaustive_and_test_size_is_ceil(n: int) -> None:
    res = paper_mode_split(np.zeros(n, dtype=np.int64), seed=1)
    _check_partition(res, n)
    assert res.n_test == math.ceil(0.3 * n)
    assert res.n_train == n - res.n_test


def test_paper_split_same_seed_same_different_seed_different() -> None:
    y = _y()
    a, b, c = paper_mode_split(y, seed=7), paper_mode_split(y, seed=7), paper_mode_split(y, seed=8)
    assert np.array_equal(a.test_idx, b.test_idx) and np.array_equal(a.train_idx, b.train_idx)
    assert not np.array_equal(a.test_idx, c.test_idx)


def test_paper_split_is_shuffled_and_unstratified() -> None:
    y = _y(90, 10)
    res = paper_mode_split(y, seed=0)
    assert not np.array_equal(res.test_idx, np.arange(res.n_test))  # shuffled, not a tail cut
    # unstratified: across seeds the test positive count varies (it is fixed under stratification)
    pos = {paper_mode_split(y, seed=s).class_counts_test.get(1, 0) for s in range(30)}
    assert len(pos) > 1


def test_paper_split_records_class_counts_and_summary() -> None:
    y = _y()
    res = paper_mode_split(y, seed=3)
    assert sum(res.class_counts_train.values()) == res.n_train
    assert sum(res.class_counts_test.values()) == res.n_test
    assert res.class_counts_train[1] + res.class_counts_test[1] == 30
    s = res.summary()
    assert s["mode"] == "paper" and s["fold"] is None and s["seed"] == 3
    assert s["n_test"] == 30


def test_paper_split_accepts_series_and_rejects_bad_input() -> None:
    assert paper_mode_split(pd.Series(_y()), seed=0).n_test == 30
    with pytest.raises(ValueError, match="at least 2"):
        paper_mode_split(np.array([0]), seed=0)
    with pytest.raises(ValueError, match="test_size"):
        paper_mode_split(_y(), seed=0, test_size=1.0)
    with pytest.raises(ValueError, match="one-dimensional"):
        paper_mode_split(np.zeros((3, 2), dtype=np.int64), seed=0)
    with pytest.raises(ValueError, match="integer"):
        paper_mode_split(np.array([0.5, 1.5, 0.5]), seed=0)


# ------------------------------------------------------------------------ honest_mode_folds
def test_honest_each_row_in_exactly_one_test_fold_and_folds_partition() -> None:
    y = _y(73, 27)
    folds = list(honest_mode_folds(y, seed=0, k=5))
    assert [f.fold for f in folds] == [0, 1, 2, 3, 4]
    tests = np.concatenate([f.test_idx for f in folds])
    assert np.array_equal(np.sort(tests), np.arange(y.size))  # each row exactly once
    for f in folds:
        _check_partition(f, y.size)
        assert f.mode == "honest"


def test_honest_class_proportions_preserved_per_fold_within_one_row() -> None:
    y = _y(73, 27)
    for f in honest_mode_folds(y, seed=2, k=5):
        for cls, total in ((0, 73), (1, 27)):
            expected = total / 5
            assert abs(f.class_counts_test[cls] - expected) <= 1
            assert abs(f.class_counts_train[cls] - total * 4 / 5) <= 1


def test_honest_keeps_natural_distribution_no_balancing() -> None:
    y = _y(90, 10)
    for f in honest_mode_folds(y, seed=0, k=5):
        assert f.n_train + f.n_test == y.size  # nothing added or removed
        assert abs(f.class_counts_test[1] / f.n_test - 0.10) <= 0.05
        assert f.class_counts_train[1] / f.n_train < 0.15  # train is not balanced either


def test_honest_deterministic_by_seed_and_k_configurable() -> None:
    y = _y()
    a = [f.test_idx for f in honest_mode_folds(y, seed=4)]
    b = [f.test_idx for f in honest_mode_folds(y, seed=4)]
    c = [f.test_idx for f in honest_mode_folds(y, seed=5)]
    assert all(np.array_equal(p, q) for p, q in zip(a, b, strict=True))
    assert not all(np.array_equal(p, q) for p, q in zip(a, c, strict=True))
    assert len(list(honest_mode_folds(y, seed=0, k=3))) == 3


def test_honest_edge_cases() -> None:
    with pytest.raises(ValueError, match="at least 2"):
        list(honest_mode_folds(_y(), seed=0, k=1))
    with pytest.raises(ValueError, match="smallest class has 3"):
        list(honest_mode_folds(_y(97, 3), seed=0, k=5))
    with pytest.raises(ValueError, match="empty"):
        list(honest_mode_folds(np.array([], dtype=np.int64), seed=0))


def test_honest_folds_are_lazy_generator() -> None:
    assert inspect.isgenerator(honest_mode_folds(_y(), seed=0))


# ------------------------------------------------------------- spy: only train rows reach fit
class _RecordingStep:
    """A fitted-step stand-in that records the row labels every ``fit`` call receives."""

    def __init__(self) -> None:
        self.seen: list[np.ndarray] = []

    def fit(self, x: pd.DataFrame, y: pd.Series | None = None) -> Self:
        self.seen.append(x.index.to_numpy())
        return self

    def transform(self, x: pd.DataFrame) -> pd.DataFrame:
        return x


def _xy(n: int = 100) -> tuple[pd.DataFrame, pd.Series]:
    rng = np.random.default_rng(0)
    y = pd.Series(_y(n * 7 // 10, n - n * 7 // 10), name="label")
    x = pd.DataFrame({"a": rng.normal(size=n), "b": rng.normal(size=n)})
    return x, y


def test_spy_no_test_row_ever_reaches_fit_in_honest_mode() -> None:
    x, y = _xy()
    spy = _RecordingStep()
    for f in honest_mode_folds(y.to_numpy(), seed=0, k=5):
        spy.fit(x.iloc[f.train_idx], y.iloc[f.train_idx])
        assert np.intersect1d(spy.seen[-1], f.test_idx).size == 0
        assert np.array_equal(np.sort(spy.seen[-1]), f.train_idx)
    assert len(spy.seen) == 5


def test_fitted_scaler_state_is_independent_of_test_rows_in_honest_mode() -> None:
    x, y = _xy()
    for f in honest_mode_folds(y.to_numpy(), seed=1, k=5):
        scaler = Standardizer().fit(x.iloc[f.train_idx])
        before = (scaler.mean_.copy(), scaler.scale_.copy())  # type: ignore[union-attr]
        perturbed = x.copy()
        perturbed.iloc[f.test_idx] += 1e6  # a held-out perturbation must not change fitted state
        refit = Standardizer().fit(perturbed.iloc[f.train_idx])
        assert np.array_equal(before[0], refit.mean_)  # type: ignore[arg-type]
        assert np.array_equal(before[1], refit.scale_)  # type: ignore[arg-type]
        assert not np.allclose(x.iloc[f.train_idx].mean(), x.mean())  # train != full-data fit


# ------------------------------------------------------------------ metadata never in matrices
def test_metadata_source_and_raw_label_never_in_the_matrix_after_a_split() -> None:
    n = 60
    rng = np.random.default_rng(0)
    frame = pd.DataFrame(
        {
            "f1": rng.normal(size=n),
            "f2": rng.normal(size=n),
            "label": _y(40, 20),
            "attack_category": ["x"] * n,
            "attack_type": ["raw"] * n,
            "source_file": ["a"] * n,
            "Timestamp": ["t"] * n,
        }
    )
    ds = LoadedDataset(
        frame=frame,
        label_column="label",
        category_column="attack_category",
        natural_positive_rate=20 / 60,
        raw_label_column="attack_type",
        metadata_columns=("source_file", "Timestamp"),
    )
    cols = ds.feature_columns()
    banned = {*ds.metadata_columns, "source_file", ds.category_column, ds.raw_label_column}
    assert set(cols).isdisjoint(banned) and "label" not in cols
    res = paper_mode_split(ds.frame[ds.label_column].to_numpy(), seed=0)
    for idx in (res.train_idx, res.test_idx):
        assert list(ds.frame[cols].iloc[idx].columns) == ["f1", "f2"]
    # the splitters take labels only: they have no way to see, return or drop a column
    assert list(inspect.signature(paper_mode_split).parameters) == ["y", "seed", "test_size"]
    assert list(inspect.signature(honest_mode_folds).parameters) == ["y", "seed", "k"]


# ---------------------------------------------------------------------------- order documented
def test_paper_mode_order_filters_then_smote_tomek_then_split_then_fit_on_train() -> None:
    """Through the public helpers the only available order is filters -> SMOTETomek -> split -> fit.

    ``paper_mode_split`` takes labels of whatever it is handed, so the split indexes the S3
    (balanced) frame, test size = ceil(0.3 * n_balanced), and synthetic rows can land on either
    side (DEV-01). ``honest_mode_folds`` on the same cleaned labels leaves the natural prior.
    """
    rng = np.random.default_rng(0)
    n = 300
    y = pd.Series(np.r_[np.zeros(240, dtype=int), np.ones(60, dtype=int)], name="label")
    x = pd.DataFrame({"f1": rng.normal(size=n) + 2 * y.to_numpy(), "f2": rng.normal(size=n)})
    frame = pd.concat([x, y], axis=1)
    cleaned = clean_rows(frame, ["f1", "f2"], "label").frame  # S2
    x2, y2 = cleaned[["f1", "f2"]], cleaned["label"]
    xb, yb, report = smote_tomek(x2, y2, seed=0)  # S3
    assert yb.value_counts().nunique() == 1 and len(yb) > len(y2)
    res = paper_mode_split(yb.to_numpy(), seed=0)  # S4
    assert res.n_test == math.ceil(0.3 * len(yb)) and res.test_idx.max() < len(yb)
    scaler = Standardizer().fit(xb.iloc[res.train_idx])  # fit on train split only
    assert not np.allclose(scaler.mean_, xb.mean().to_numpy())  # type: ignore[arg-type]
    assert report.synthetic > 0
    # honest folds see the unbalanced cleaned labels: natural prior, not .5
    for f in honest_mode_folds(y2.to_numpy(), seed=0, k=5):
        assert abs(f.class_counts_test[1] / f.n_test - 0.2) < 0.03
    # D6 (iv): the two modes give different train/test row sets for the same seed
    honest0 = next(honest_mode_folds(y2.to_numpy(), seed=0, k=5))
    assert honest0.n_test != res.n_test or not np.array_equal(honest0.test_idx, res.test_idx)


# ------------------------------------------------- M6b helpers (docs/DEVIATIONS.md DEV-33)
def test_synthetic_fold_assignment_is_seeded_with_equal_shares() -> None:
    from apt_ids.split.splitters import synthetic_fold_assignment

    y = np.array([1] * 23 + [0] * 8)
    a = synthetic_fold_assignment(y, 5, seed=4)
    assert np.array_equal(a, synthetic_fold_assignment(y, 5, seed=4))
    assert not np.array_equal(a, synthetic_fold_assignment(y, 5, seed=5))
    for cls, m in ((1, 23), (0, 8)):
        counts = np.bincount(a[y == cls], minlength=5)
        assert counts.sum() == m and counts.max() - counts.min() <= 1
    assert a.min() == 0 and a.max() == 4
    assert synthetic_fold_assignment(np.array([], dtype=np.int64), 5, 0).size == 0
    with pytest.raises(ValueError, match="at least 2"):
        synthetic_fold_assignment(y, 1, 0)


def test_prevalence_matched_indices() -> None:
    from apt_ids.split.splitters import prevalence_matched_indices

    y = np.array([0] * 70 + [1] * 30)
    idx = prevalence_matched_indices(y, 3)
    assert np.array_equal(idx, np.sort(idx)) and len(set(idx.tolist())) == idx.size
    assert (y[idx] == 1).sum() == 30 and (y[idx] == 0).sum() == 30  # prevalence exactly .5
    assert set(np.flatnonzero(y == 1)) <= set(idx.tolist())  # every minority row kept
    assert np.array_equal(idx, prevalence_matched_indices(y, 3))  # seeded
    assert not np.array_equal(idx, prevalence_matched_indices(y, 4))
    flipped = prevalence_matched_indices(1 - y, 3)  # the majority may be the positive class
    assert ((1 - y)[flipped] == 1).sum() == ((1 - y)[flipped] == 0).sum() == 30
    even = np.array([0, 1] * 10)
    assert np.array_equal(prevalence_matched_indices(even, 0), np.arange(20))
    with pytest.raises(ValueError, match="both classes"):
        prevalence_matched_indices(np.zeros(5, dtype=int), 0)
