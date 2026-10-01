from __future__ import annotations

import pandas as pd
import pytest

from apt_ids.data.contract import LoadedDataset, LoaderError
from apt_ids.data.sampling import round_count, round_half_up, stratified_sample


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


def _grouped() -> pd.DataFrame:
    # file f1: a=25, b=5 ; file f2: a=10, b=5, c=3. Interleaved so row order is not blockwise.
    rows = (
        [("f1", "a")] * 25
        + [("f1", "b")] * 5
        + [("f2", "a")] * 10
        + [("f2", "b")] * 5
        + [("f2", "c")] * 3
    )
    rows = rows[::2] + rows[1::2]
    f = pd.DataFrame(rows, columns=["src", "cls"])
    f["x"] = range(len(f))
    return f


def test_within_counts_per_group_and_class_cell() -> None:
    res = stratified_sample(_grouped(), "cls", 0.4, seed=0, within="src")
    assert res.counts == {
        ("f1", "a"): 10,
        ("f1", "b"): 2,
        ("f2", "a"): 4,
        ("f2", "b"): 2,
        ("f2", "c"): 1,
    }
    got = res.frame.groupby(["src", "cls"]).size().to_dict()
    assert got == res.counts
    assert res.dropped == ()


def test_within_counts_independent_of_seed_rows_are_not() -> None:
    f = _grouped()
    a = stratified_sample(f, "cls", 0.4, seed=1, within="src")
    b = stratified_sample(f, "cls", 0.4, seed=2, within="src")
    assert a.counts == b.counts
    assert list(a.frame["x"]) != list(b.frame["x"])
    pd.testing.assert_frame_equal(a.frame, stratified_sample(f, "cls", 0.4, 1, within="src").frame)


def test_within_preserves_original_row_order_and_does_not_mutate() -> None:
    f = _grouped()
    snapshot = f.copy()
    out = stratified_sample(f, "cls", 0.5, seed=0, within="src").frame
    assert out.index.is_monotonic_increasing
    assert set(out.index) <= set(f.index)
    pd.testing.assert_frame_equal(f, snapshot)


def test_within_none_equals_global_and_matches_default() -> None:
    f = _grouped()
    a = stratified_sample(f, "cls", 0.4, seed=3)
    b = stratified_sample(f, "cls", 0.4, seed=3, within=None, rounding="half_up")
    pd.testing.assert_frame_equal(a.frame, b.frame)
    assert a.counts == b.counts


def test_rounding_rules_differ_on_ties() -> None:
    # 25 * 0.02 = 0.5 -> half_up 1, half_even 0 ; 5 * 0.5 = 2.5 -> 3 vs 2 ; 3 * 0.5 = 1.5 -> 2 vs 2
    assert round_count(0.02, 25, "half_up") == 1
    assert round_count(0.02, 25, "half_even") == 0
    assert round_count(0.5, 5, "half_up") == 3
    assert round_count(0.5, 5, "half_even") == 2
    assert round_count(0.5, 3, "half_up") == round_count(0.5, 3, "half_even") == 2
    assert round_count(0.002, 250, "half_up") == 1  # exact despite float noise in 0.002 * 250
    assert round_count(0.002, 250, "half_even") == 0
    assert round_count(0.4, 7, "half_up") == round_count(0.4, 7, "half_even") == 3  # 2.8, no tie


def test_rounding_rule_changes_sample_counts_and_reports_zero_cells() -> None:
    f = _grouped()
    up = stratified_sample(f, "cls", 0.02, seed=0, within="src", rounding="half_up")
    even = stratified_sample(f, "cls", 0.02, seed=0, within="src", rounding="half_even")
    assert up.counts == {("f1", "a"): 1}  # 25 * 0.02 = 0.5 -> 1; everything else rounds to 0
    assert even.counts == {}
    assert set(up.dropped) == {("f1", "b"), ("f2", "a"), ("f2", "b"), ("f2", "c")}
    assert ("f1", "a") in even.dropped
    assert len(even.frame) == 0


def test_unknown_rounding_raises() -> None:
    with pytest.raises(LoaderError):
        stratified_sample(_grouped(), "cls", 0.5, 0, rounding="floor")  # type: ignore[arg-type]
    with pytest.raises(LoaderError):
        round_count(0.5, 3, "ceil")  # type: ignore[arg-type]


def test_within_missing_or_nan_raises() -> None:
    with pytest.raises(LoaderError):
        stratified_sample(_grouped(), "cls", 0.5, 0, within="nope")
    f = _grouped()
    f.loc[0, "src"] = None
    with pytest.raises(LoaderError):
        stratified_sample(f, "cls", 0.5, 0, within="src")


def test_within_categorical_column_works() -> None:
    f = _grouped()
    f["src"] = pd.Categorical(f["src"], categories=["f2", "f1"])
    res = stratified_sample(f, "cls", 0.4, seed=0, within="src")
    assert res.counts[("f1", "a")] == 10


def test_feature_columns_excludes_label_category_raw_label_and_metadata() -> None:
    f = pd.DataFrame({"f1": [1], "label": [0], "cat": ["n"], "raw": ["n"], "src": ["a"], "f2": [2]})
    ds = LoadedDataset(f, "label", "cat", 0.0, raw_label_column="raw", metadata_columns=("src",))
    assert ds.feature_columns() == ["f1", "f2"]
    bare = LoadedDataset(f, "label", "cat", 0.0)
    assert bare.metadata_columns == () and bare.feature_columns() == ["f1", "raw", "src", "f2"]
