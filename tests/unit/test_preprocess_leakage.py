"""Leakage invariants (docs/ARCHITECTURE.md D6) and the Q10 test (DEV-21 Amendment 1)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from apt_ids.data.contract import LoadedDataset
from apt_ids.preprocess.features import PearsonFilter
from apt_ids.preprocess.rows import clean_rows, dedupe_key


def _dataset() -> LoadedDataset:
    frame = pd.DataFrame(
        {
            "f1": [1.0, 1.0, 2.0],
            "f2": [3.0, 3.0, 4.0],
            "label": [0, 0, 1],
            "attack_category": ["benign", "benign", "dos"],
            "attack_type": ["BENIGN", "BENIGN", "DoS Hulk"],
            "source_file": pd.Categorical(["a", "b", "a"]),
            "Timestamp": ["t1", "t2", "t3"],
        }
    )
    return LoadedDataset(
        frame=frame,
        label_column="label",
        category_column="attack_category",
        natural_positive_rate=1 / 3,
        raw_label_column="attack_type",
        metadata_columns=("source_file", "Timestamp"),
    )


def test_dedupe_key_excludes_metadata_source_file_category_and_raw_label() -> None:
    ds = _dataset()
    key = dedupe_key(ds.feature_columns(), ds.label_column)
    assert key == ["f1", "f2", "label"]
    for banned in (*ds.metadata_columns, "source_file", ds.category_column, ds.raw_label_column):
        assert banned not in key
    assert set(ds.metadata_columns).isdisjoint(ds.feature_columns())  # D6: metadata not features


def test_cross_file_duplicates_with_different_source_file_are_removed() -> None:
    ds = _dataset()
    res = clean_rows(ds.frame, ds.feature_columns(), ds.label_column)
    assert res.dropped("duplicates") == 1  # rows 0 and 1 differ only in metadata / raw columns
    assert list(res.frame.index) == [0, 2]


def test_differing_raw_label_alone_does_not_keep_a_duplicate() -> None:
    ds = _dataset()
    frame = ds.frame.copy()
    frame["attack_type"] = pd.Categorical(["X", "Y", "Z"])
    res = clean_rows(frame, ds.feature_columns(), ds.label_column)
    assert list(res.frame.index) == [0, 2]


def test_feature_matrix_columns_after_filters_exclude_non_features() -> None:
    ds = _dataset()
    res = clean_rows(ds.frame, ds.feature_columns(), ds.label_column)
    x = res.frame[ds.feature_columns()]
    for banned in ("source_file", "Timestamp", "attack_type", "attack_category", "label"):
        assert banned not in x.columns


def test_q10_both_fwd_header_length_columns_pass_s0_and_exactly_one_survives_pearson() -> None:
    """CIC-IDS2017-shaped frame: the repeated column keeps both copies in S0 (``.1`` suffix) and
    the Pearson > 0.90 filter leaves exactly one of the two (DEV-21 Amendment 1, Q10)."""
    rng = np.random.default_rng(0)
    n = 120
    hdr = rng.integers(20, 400, n).astype("float64")
    frame = pd.DataFrame(
        {
            "Destination Port": rng.integers(1, 65535, n).astype("float64"),
            "Fwd Header Length": hdr,
            "Bwd Header Length": rng.integers(20, 400, n).astype("float64"),
            "Fwd Header Length.1": hdr.copy(),
            "Flow Duration": rng.normal(size=n),
            "attack_type": ["BENIGN"] * n,
            "attack_category": ["Benign"] * n,
            "label": rng.integers(0, 2, n),
            "source_file": pd.Categorical(["Monday"] * n),
        }
    )
    ds = LoadedDataset(
        frame=frame,
        label_column="label",
        category_column="attack_category",
        natural_positive_rate=float(frame["label"].mean()),
        raw_label_column="attack_type",
        metadata_columns=("source_file",),
    )
    feats = ds.feature_columns()
    assert "Fwd Header Length" in feats and "Fwd Header Length.1" in feats  # S0: both present
    cleaned = clean_rows(ds.frame, feats, ds.label_column).frame
    kept = PearsonFilter(0.90).fit(cleaned[feats]).kept_columns_
    survivors = [c for c in kept if c.startswith("Fwd Header Length")]
    assert survivors == ["Fwd Header Length"]  # exactly one; the later column is dropped
    # the same holds when the two columns are strongly correlated but not identical
    frame["Fwd Header Length.1"] = hdr * 1.01 + rng.normal(0, 0.5, n)
    near = PearsonFilter(0.90).fit(frame[feats]).kept_columns_
    assert len([c for c in near if c.startswith("Fwd Header Length")]) == 1


def test_fitted_state_unchanged_when_held_out_rows_are_perturbed() -> None:
    rng = np.random.default_rng(4)
    x = pd.DataFrame(rng.normal(size=(100, 3)), columns=list("abc"))
    x["d"] = x["a"] * 2
    step = PearsonFilter().fit(x.iloc[:60])
    state = step.drop_columns_
    held = x.iloc[60:].copy() * 1e6
    step.transform(held)
    assert step.drop_columns_ == state
