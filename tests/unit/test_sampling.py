from __future__ import annotations

import pandas as pd
import pytest

from apt_ids.data.contract import LoaderError
from apt_ids.data.sampling import round_half_up, stratified_sample


def _frame() -> pd.DataFrame:
    cls = ["a"] * 10 + ["b"] * 25 + ["c"] * 3
    return pd.DataFrame({"cls": cls, "x": range(len(cls))}, index=range(100, 100 + len(cls)))


def test_round_half_up_is_not_bankers_rounding() -> None:
    assert round_half_up(0.5, 5) == 3  # 2.5 -> 3 (Python round() gives 2)
    assert round_half_up(0.5, 7) == 4
    assert round_half_up(0.4, 5) == 2
    assert round_half_up(0.4, 4) == 2  # 1.6
    assert round_half_up(0.1, 5) == 1  # 0.5 -> 1, exact despite float 0.1


def test_exact_counts_per_class() -> None:
    res = stratified_sample(_frame(), "cls", 0.4, seed=0)
    assert res.counts == {"a": 4, "b": 10, "c": 1}  # 1.2 -> 1
    assert res.frame["cls"].value_counts().to_dict() == {"b": 10, "a": 4, "c": 1}
    assert res.dropped == ()


def test_no_replacement_and_rows_come_from_input() -> None:
    f = _frame()
    out = stratified_sample(f, "cls", 0.9, seed=3).frame
    assert out["x"].is_unique
    assert set(out.index) <= set(f.index)
    assert out.index.is_monotonic_increasing


def test_seed_reproducible_and_seed_changes_rows_not_counts() -> None:
    f = _frame()
    a = stratified_sample(f, "cls", 0.4, seed=1)
    b = stratified_sample(f, "cls", 0.4, seed=1)
    c = stratified_sample(f, "cls", 0.4, seed=2)
    pd.testing.assert_frame_equal(a.frame, b.frame)
    assert a.counts == c.counts
    assert list(a.frame["x"]) != list(c.frame["x"])


def test_zero_rounding_class_dropped_and_reported() -> None:
    res = stratified_sample(_frame(), "cls", 0.1, seed=0)  # c: 0.3 -> 0
    assert res.dropped == ("c",)
    assert "c" not in set(res.frame["cls"])
    assert res.counts == {"a": 1, "b": 3}


def test_input_not_mutated() -> None:
    f = _frame()
    snapshot = f.copy()
    stratified_sample(f, "cls", 0.5, seed=0)
    pd.testing.assert_frame_equal(f, snapshot)


@pytest.mark.parametrize("frac", [0, -0.1, 1.5, True, "0.4"])
def test_bad_frac_raises(frac: object) -> None:
    with pytest.raises(LoaderError):
        stratified_sample(_frame(), "cls", frac, seed=0)  # type: ignore[arg-type]


def test_frac_one_keeps_everything() -> None:
    f = _frame()
    out = stratified_sample(f, "cls", 1.0, seed=0).frame
    pd.testing.assert_frame_equal(out, f)


def test_missing_column_and_nan_class_raise() -> None:
    with pytest.raises(LoaderError):
        stratified_sample(_frame(), "nope", 0.5, seed=0)
    f = _frame()
    f.loc[100, "cls"] = None
    with pytest.raises(LoaderError):
        stratified_sample(f, "cls", 0.5, seed=0)


def test_bad_seed_raises() -> None:
    with pytest.raises(ValueError):
        stratified_sample(_frame(), "cls", 0.5, seed=-1)
