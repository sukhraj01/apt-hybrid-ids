"""Pins third-party behaviour that DEV-02 and DEV-10 rely on; a failure after a dependency
upgrade means the docs' assumption is stale."""

from __future__ import annotations

import math

import numpy as np
import pytest
from imblearn.combine import SMOTETomek
from imblearn.over_sampling import SMOTE
from imblearn.under_sampling import TomekLinks
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split


def _n_test(n: int) -> int:
    X = np.arange(n)
    _, X_te = train_test_split(X, test_size=0.3)
    return int(len(X_te))


@pytest.mark.parametrize("n", [10, 99, 100, 101, 1000, 1001, 1002, 12345, 51942, 100000])
def test_n_test_is_ceil_of_0_3_n(n: int) -> None:
    assert _n_test(n) == math.ceil(0.3 * n)


def test_ceil_differs_from_round_at_1001() -> None:
    assert math.ceil(0.3 * 1001) == 301
    assert round(0.3 * 1001) == 300
    assert _n_test(1001) == 301


# (inclusive n range from DEV-10, paper's test size)
DEV10_RANGES = {
    "CSE-CIC-IDS2018": (51_941, 51_943, 15_583),
    "CIC-IDS2017": (89_051, 89_053, 26_716),
    "NSL-KDD": (57_771, 57_773, 17_332),
    "UNSW-NB15": (42_601, 42_603, 12_781),
}


@pytest.mark.parametrize("name", list(DEV10_RANGES))
def test_dev10_ranges_are_tight(name: str) -> None:
    lo, hi, target = DEV10_RANGES[name]
    for n in range(lo, hi + 1):
        assert _n_test(n) == target, f"{name} n={n}"
    assert _n_test(lo - 1) == target - 1, f"{name} lower edge"
    assert _n_test(hi + 1) == target + 1, f"{name} upper edge"


def _imbalanced() -> tuple[np.ndarray, np.ndarray]:
    X, y = make_classification(
        n_samples=3000,
        n_features=10,
        n_informative=5,
        weights=[0.85, 0.15],
        class_sep=1.0,
        random_state=0,
    )
    return X, y


def test_smotetomek_defaults() -> None:
    X, y = _imbalanced()
    n_b = int(np.bincount(y).max())
    assert 0.80 < n_b / len(y) < 0.90

    sampler = SMOTETomek(random_state=0)
    assert sampler.sampling_strategy == "auto"

    _, y_res = sampler.fit_resample(X, y)
    counts = np.bincount(y_res)
    assert counts[0] == counts[1], counts
    assert counts[0] <= n_b

    assert isinstance(sampler.smote_, SMOTE)
    assert sampler.smote_.k_neighbors == 5
    assert sampler.smote_.sampling_strategy == "auto"
    assert isinstance(sampler.tomek_, TomekLinks)
    assert sampler.tomek_.sampling_strategy == "all"


def test_smote_alone_equalises_to_majority_count() -> None:
    X, y = _imbalanced()
    n_b = int(np.bincount(y).max())
    _, y_res = SMOTE(random_state=0).fit_resample(X, y)
    assert np.bincount(y_res).tolist() == [n_b, n_b]
