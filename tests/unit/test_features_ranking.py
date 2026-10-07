"""Ranking helpers of ``features/ranking.py`` (DEV-36): top-k, ranks, Spearman, binning."""

from __future__ import annotations

import numpy as np
import pytest

from apt_ids.features import ranking as rk


def test_rank_features_sorts_descending_and_keeps_input_order_on_ties() -> None:
    r = rk.rank_features(["a", "b", "c", "d"], [0.1, 0.5, 0.5, 0.2])
    assert [f.name for f in r] == ["b", "c", "d", "a"]
    assert [f.rank for f in r] == [1, 2, 3, 4]
    assert rk.top_k(r, 2) == ("b", "c")
    assert rk.top_k(r, 10) == ("b", "c", "d", "a")  # fewer features than k
    assert rk.top_k(r, 0) == ()


def test_rank_features_rejects_bad_input() -> None:
    with pytest.raises(ValueError, match="2 names but 1"):
        rk.rank_features(["a", "b"], [1.0])
    with pytest.raises(ValueError, match="unique"):
        rk.rank_features(["a", "a"], [1.0, 2.0])
    with pytest.raises(ValueError, match=">= 0"):
        rk.top_k([], -1)
    assert rk.rank_features([], []) == ()


def test_feature_rank_finds_a_column_and_handles_an_absent_one() -> None:
    r = rk.rank_features(["Dst Port", "x", "y"], [0.2, 0.9, 0.1])
    found = rk.feature_rank(r, "Dst Port")
    assert found is not None and found.rank == 2 and found.score == 0.2
    assert rk.feature_rank(r, "Destination Port") is None  # the dataset's column is absent
    assert rk.feature_rank(r, None) is None  # a dataset without a port column
    assert rk.feature_rank((), "Dst Port") is None


def test_mean_abs_is_the_column_mean_of_absolute_values() -> None:
    v = np.array([[1.0, -2.0], [-3.0, 2.0]])
    assert rk.mean_abs(v).tolist() == [2.0, 2.0]
    with pytest.raises(ValueError, match="non-empty 2-D"):
        rk.mean_abs(np.zeros((0, 3)))
    with pytest.raises(ValueError, match="non-empty 2-D"):
        rk.mean_abs(np.zeros(3))


def test_average_ranks_share_the_mean_rank_among_ties() -> None:
    assert rk.average_ranks([10.0, 20.0, 20.0, 5.0]).tolist() == [2.0, 3.5, 3.5, 1.0]
    assert rk.average_ranks([]).tolist() == []


def test_spearman_known_values() -> None:
    assert rk.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert rk.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    # monotone but not linear: still exactly 1
    assert rk.spearman([1, 2, 3, 4], [1, 4, 9, 100]) == pytest.approx(1.0)
    # hand value with a tie: ranks (1, 2.5, 2.5, 4) vs (1, 2, 3, 4): rho = 0.9486832981
    assert rk.spearman([1, 2, 2, 3], [1, 2, 3, 4]) == pytest.approx(0.9486832981)


def test_spearman_is_undefined_for_constant_or_too_short_input() -> None:
    assert rk.spearman([1.0], [2.0]) is None
    assert rk.spearman([], []) is None
    assert rk.spearman([3, 3, 3], [1, 2, 3]) is None  # zero rank variance on one side
    with pytest.raises(ValueError, match="equal length"):
        rk.spearman([1, 2], [1, 2, 3])


def test_compare_rankings_uses_the_common_names_only() -> None:
    shap = {"a": 0.9, "b": 0.5, "c": 0.1, "only_shap": 5.0}
    mi = {"c": 0.01, "b": 0.2, "a": 0.7, "only_mi": 9.0}
    got = rk.compare_rankings(shap, mi)
    assert got.n == 3 and got.spearman == pytest.approx(1.0)
    flipped = rk.compare_rankings(shap, {"a": 0.1, "b": 0.5, "c": 0.9})
    assert flipped.spearman == pytest.approx(-1.0)
    none = rk.compare_rankings({"a": 1.0}, {"b": 1.0})
    assert none.n == 0 and none.spearman is None


def test_top_overlap_counts_shared_names_in_the_first_k() -> None:
    assert rk.top_overlap(["a", "b", "c"], ["c", "b", "x"], 2) == 1
    assert rk.top_overlap(["a", "b", "c"], ["c", "b", "a"], 3) == 3
    assert rk.top_overlap(["a"], ["a", "b"], 5) == 1  # k above the list length


def test_subsample_is_seeded_sorted_unique_and_a_function_of_its_arguments_only() -> None:
    a = rk.subsample_indices(10_000, 2000, 0)
    b = rk.subsample_indices(10_000, 2000, 0)
    assert a.tolist() == b.tolist()
    assert len(a) == 2000 == len(set(a.tolist())) and a.tolist() == sorted(a.tolist())
    assert a.min() >= 0 and a.max() < 10_000
    assert a.tolist() != rk.subsample_indices(10_000, 2000, 1).tolist()  # the seed matters
    # all rows when there are not more than ``size``
    assert rk.subsample_indices(5, 2000, 0).tolist() == [0, 1, 2, 3, 4]
    assert rk.subsample_indices(2000, 2000, 7).tolist() == list(range(2000))
    assert rk.subsample_indices(0, 10, 0).tolist() == []
    with pytest.raises(ValueError):
        rk.subsample_indices(10, 0, 0)


def test_value_percentiles_are_in_unit_interval_and_tie_aware() -> None:
    p = rk.value_percentiles([5.0, 1.0, 5.0, 9.0])
    assert p.tolist() == [0.625, 0.25, 0.625, 1.0]
    assert rk.value_percentiles([]).tolist() == []


def test_bin_column_counts_every_row_once_and_averages_percentiles() -> None:
    shap_v = np.array([0.0, 0.1, 0.2, 1.0])
    pct = np.array([0.25, 0.5, 0.75, 1.0])
    b = rk.bin_column(shap_v, pct, 2)
    assert b.edges == (0.0, 0.5, 1.0)
    assert b.counts == (3, 1)  # the maximum falls in the last (right-closed) bin
    assert b.mean_pct == (pytest.approx(0.5), pytest.approx(1.0))
    wide = rk.bin_column(shap_v, pct, 10)
    assert sum(wide.counts) == 4 and len(wide.edges) == 11
    assert any(m is None for m in wide.mean_pct)  # empty bins carry no mean


def test_bin_column_of_a_constant_column_is_one_bin_and_bad_input_raises() -> None:
    b = rk.bin_column(np.array([0.3, 0.3, 0.3]), np.array([0.2, 0.5, 0.8]), 60)
    assert b.counts == (3,) and b.edges == (0.3, 0.3) and b.mean_pct == (pytest.approx(0.5),)
    with pytest.raises(ValueError):
        rk.bin_column(np.zeros(3), np.zeros(2))
    with pytest.raises(ValueError):
        rk.bin_column(np.array([]), np.array([]))
    with pytest.raises(ValueError, match="n_bins"):
        rk.bin_column(np.zeros(3), np.zeros(3), 0)
