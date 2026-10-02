"""Fitted preprocessing steps: state is learned on train only and applied unchanged."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from apt_ids.preprocess.features import (
    MutualInfoSelector,
    OneHotEncoder,
    PearsonFilter,
    Standardizer,
    fit_transform,
)


def _xy(n: int = 200, seed: int = 0) -> tuple[pd.DataFrame, pd.Series]:
    rng = np.random.default_rng(seed)
    y = pd.Series(rng.integers(0, 2, n), name="label")
    signal = y.to_numpy() + rng.normal(0, 0.3, n)
    x = pd.DataFrame(
        {
            "sig": signal,
            "noise1": rng.normal(size=n),
            "noise2": rng.normal(size=n),
            "noise3": rng.normal(size=n),
            "weak": 0.2 * y.to_numpy() + rng.normal(size=n),
        }
    )
    return x, y


# ---------------------------------------------------------------------------------- one-hot
def test_one_hot_replaces_column_and_unseen_category_is_all_zero() -> None:
    train = pd.DataFrame({"Protocol": [6.0, 17.0, 6.0, 0.0], "x": [1.0, 2.0, 3.0, 4.0]})
    enc = OneHotEncoder(["Protocol"]).fit(train)
    assert enc.categories_["Protocol"] == [0.0, 6.0, 17.0]
    out = enc.transform(pd.DataFrame({"Protocol": [6.0, 99.0], "x": [9.0, 8.0]}))
    assert list(out.columns) == ["x", "Protocol_0", "Protocol_6", "Protocol_17"]
    assert out.loc[0, "Protocol_6"] == 1.0
    assert out.loc[1, ["Protocol_0", "Protocol_6", "Protocol_17"]].sum() == 0.0
    assert out["Protocol_6"].dtype == np.float64


def test_one_hot_skips_absent_columns_and_requires_fit() -> None:
    frame = pd.DataFrame({"x": [1.0, 2.0]})
    enc = OneHotEncoder(["Protocol"])
    with pytest.raises(RuntimeError):
        enc.transform(frame)
    enc.fit(frame)
    assert enc.skipped_columns_ == ("Protocol",)
    pd.testing.assert_frame_equal(enc.transform(frame), frame)


def test_one_hot_string_columns() -> None:
    frame = pd.DataFrame({"flag": ["SF", "S0", "SF"]})
    out = fit_transform(OneHotEncoder(["flag"]), frame)
    assert list(out.columns) == ["flag_S0", "flag_SF"]


# ----------------------------------------------------------------------------------- Pearson
def test_pearson_keeps_exactly_one_of_two_perfectly_correlated_columns() -> None:
    rng = np.random.default_rng(1)
    base = rng.normal(size=100)
    x = pd.DataFrame({"p": base, "q": 2.0 * base + 1.0, "r": rng.normal(size=100)})
    step = PearsonFilter(0.90).fit(x)
    assert step.drop_columns_ == ("q",)  # the later column of the pair goes
    assert list(step.transform(x).columns) == ["p", "r"]


def test_pearson_threshold_is_strict_and_uses_absolute_value() -> None:
    rng = np.random.default_rng(2)
    base = rng.normal(size=500)
    x = pd.DataFrame({"p": base, "neg": -base + 0.01 * rng.normal(size=500)})
    assert PearsonFilter(0.90).fit(x).drop_columns_ == ("neg",)
    assert (
        PearsonFilter(0.90).fit(pd.DataFrame({"p": base, "r": rng.normal(size=500)})).drop_columns_
        == ()
    )


def test_pearson_constant_column_is_not_dropped_and_state_is_train_only() -> None:
    x = pd.DataFrame({"c": [1.0] * 6, "v": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]})
    step = PearsonFilter().fit(x)
    assert step.drop_columns_ == ()
    # transform on different rows reuses the train-fitted drop list
    train = pd.DataFrame({"a": [1.0, 2.0, 3.0, 4.0], "b": [2.0, 4.0, 6.0, 8.0]})
    step = PearsonFilter().fit(train)
    test = pd.DataFrame({"a": [1.0, 5.0, 2.0], "b": [9.0, 1.0, 3.0]})  # uncorrelated in test
    assert list(step.transform(test).columns) == ["a"]


def test_pearson_unfitted_and_bad_threshold() -> None:
    with pytest.raises(RuntimeError):
        PearsonFilter().transform(pd.DataFrame({"a": [1.0]}))
    with pytest.raises(ValueError):
        PearsonFilter(1.0)


# ------------------------------------------------------------------------------ mutual info
def test_mi_returns_k_columns_best_first_ranking() -> None:
    x, y = _xy()
    sel = MutualInfoSelector(k=2, seed=0).fit(x, y)
    assert len(sel.selected_columns_) == 2
    assert sel.ranking_[0] == "sig"
    assert "sig" in sel.selected_columns_
    out = sel.transform(x)
    assert list(out.columns) == [c for c in x.columns if c in sel.selected_columns_]


def test_mi_k_larger_than_columns_keeps_all_and_needs_y() -> None:
    x, y = _xy()
    assert len(MutualInfoSelector(k=30).fit(x, y).selected_columns_) == x.shape[1]
    with pytest.raises(ValueError):
        MutualInfoSelector(k=2).fit(x)
    with pytest.raises(ValueError):
        MutualInfoSelector(k=0)


def test_mi_is_fit_on_train_only_test_rows_cannot_change_state() -> None:
    x, y = _xy(400)
    x_tr, y_tr = x.iloc[:300], y.iloc[:300]
    sel = MutualInfoSelector(k=2, seed=0).fit(x_tr, y_tr)
    state = (sel.ranking_, sel.selected_columns_, sel.scores_.copy())  # type: ignore[union-attr]
    # transforming (even adversarially perturbed) held-out rows must not touch the state
    x_te = x.iloc[300:].copy()
    x_te["noise1"] = x_te["sig"] * 1000
    sel.transform(x_te)
    assert sel.ranking_ == state[0] and sel.selected_columns_ == state[1]
    pd.testing.assert_series_equal(sel.scores_, state[2])  # type: ignore[arg-type]
    # and a refit on the same train rows reproduces it exactly
    again = MutualInfoSelector(k=2, seed=0).fit(x_tr, y_tr)
    assert again.ranking_ == state[0]


def test_mi_transform_unfitted_raises() -> None:
    with pytest.raises(RuntimeError):
        MutualInfoSelector().transform(pd.DataFrame({"a": [1.0]}))


# ------------------------------------------------------------------------------------ scaler
def test_scaler_fit_on_train_only_test_mean_is_not_zero() -> None:
    rng = np.random.default_rng(3)
    train = pd.DataFrame({"a": rng.normal(0.0, 1.0, 500), "b": rng.normal(10.0, 2.0, 500)})
    test = pd.DataFrame({"a": rng.normal(3.0, 1.0, 200), "b": rng.normal(20.0, 2.0, 200)})
    sc = Standardizer().fit(train)
    t_train = sc.transform(train)
    t_test = sc.transform(test)
    assert np.allclose(t_train.mean(), 0.0, atol=1e-12)
    assert np.allclose(t_train.std(ddof=0), 1.0)
    assert (t_test.mean().abs() > 1e-3).all()  # NOT recentred on its own mean
    assert sc.mean_ is not None and np.allclose(sc.mean_, train.mean().to_numpy())
    assert list(t_test.index) == list(test.index)


def test_scaler_zero_variance_column_and_column_mismatch() -> None:
    train = pd.DataFrame({"a": [1.0, 1.0, 1.0], "b": [1.0, 2.0, 3.0]})
    sc = Standardizer().fit(train)
    assert (sc.transform(train)["a"] == 0.0).all()
    with pytest.raises(ValueError):
        sc.transform(train[["b", "a"]])
    with pytest.raises(RuntimeError):
        Standardizer().transform(train)
