"""Stateless row filters: NaN/inf drop, duplicate drop, key construction, reports."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from apt_ids.preprocess.rows import (
    clean_rows,
    dedupe_key,
    drop_duplicates,
    drop_nonfinite,
)

FEATURES = ["a", "b"]


def _frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "a": [1.0, 1.0, 2.0, np.nan, 3.0, np.inf, 4.0, -np.inf],
            "b": [5.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0],
            "label": [0, 0, 1, 0, 1, 1, 0, 1],
        }
    )


def test_drop_nonfinite_drops_nan_and_both_infinities() -> None:
    res = drop_nonfinite(_frame(), FEATURES)
    assert list(res.frame.index) == [0, 1, 2, 4, 6]
    assert res.reports[0].name == "nonfinite"
    assert res.reports[0].rows_dropped == 3
    assert res.reports[0].rows_after == 5


def test_drop_nonfinite_ignores_non_numeric_and_nonfeature_columns() -> None:
    frame = pd.DataFrame({"a": [1.0, 2.0], "svc": ["x", "y"], "meta": [np.nan, np.inf]})
    res = drop_nonfinite(frame, ["a", "svc"])
    assert len(res.frame) == 2  # NaN in a non-feature column is not this filter's business


def test_drop_nonfinite_empty_frame_and_all_nan_column() -> None:
    empty = drop_nonfinite(_frame().iloc[:0], FEATURES)
    assert len(empty.frame) == 0 and empty.reports[0].rows_dropped == 0
    allnan = pd.DataFrame({"a": [np.nan] * 3, "b": [1.0, 2.0, 3.0]})
    assert len(drop_nonfinite(allnan, ["a", "b"]).frame) == 0


def test_drop_duplicates_keeps_first_and_preserves_index() -> None:
    frame = _frame().iloc[:3]
    res = drop_duplicates(frame, dedupe_key(FEATURES, "label"))
    assert list(res.frame.index) == [0, 2]
    assert res.reports[0].rows_dropped == 1


def test_same_features_different_label_is_not_a_duplicate() -> None:
    frame = pd.DataFrame({"a": [1.0, 1.0], "b": [2.0, 2.0], "label": [0, 1]})
    assert len(drop_duplicates(frame, dedupe_key(FEATURES, "label")).frame) == 2


def test_negative_zero_equals_zero_for_duplicates() -> None:
    frame = pd.DataFrame({"a": [0.0, -0.0], "b": [1.0, 1.0], "label": [0, 0]})
    assert len(drop_duplicates(frame, dedupe_key(FEATURES, "label")).frame) == 1


def test_dedupe_key_rejects_label_among_features() -> None:
    with pytest.raises(ValueError, match="label"):
        dedupe_key(["a", "label"], "label")


def test_missing_column_raises() -> None:
    with pytest.raises(KeyError, match="nope"):
        drop_duplicates(_frame(), ["a", "nope"])
    with pytest.raises(KeyError, match="nope"):
        drop_nonfinite(_frame(), ["nope"])


def test_clean_rows_runs_nonfinite_then_duplicates_and_reports_each() -> None:
    res = clean_rows(_frame(), FEATURES, "label")
    assert [r.name for r in res.reports] == ["nonfinite", "duplicates"]
    assert res.dropped("nonfinite") == 3
    assert res.dropped("duplicates") == 1
    assert list(res.frame.index) == [0, 2, 4, 6]
    with pytest.raises(KeyError):
        res.dropped("other")


def test_clean_rows_is_deterministic_and_does_not_mutate_input() -> None:
    frame = _frame()
    before = frame.copy()
    first = clean_rows(frame, FEATURES, "label").frame
    second = clean_rows(frame, FEATURES, "label").frame
    pd.testing.assert_frame_equal(first, second)
    pd.testing.assert_frame_equal(frame, before)
