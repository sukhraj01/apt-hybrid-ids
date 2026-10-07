"""Day mapping, day splits and stratified partition helpers (DEV-38 items 2-4)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from apt_ids.data import cic_ids2017
from apt_ids.split.cross_day import (
    DAY_OF_STEM,
    DAY_SPLITS,
    DAYS,
    day_split,
    days_of,
    round_half_up,
    stratified_partition,
    stratified_subsample,
)


def test_day_mapping_covers_exactly_the_eight_loader_files() -> None:
    stems = [Path(f).stem for f in cic_ids2017.FILES]
    assert sorted(DAY_OF_STEM) == sorted(stems)
    assert set(DAY_OF_STEM.values()) == set(DAYS)


def test_day_mapping_values_by_file_name() -> None:
    expected = {
        "Monday-WorkingHours": "Monday",
        "Tuesday-WorkingHours": "Tuesday",
        "Wednesday-workingHours": "Wednesday",
        "Thursday-WorkingHours-Morning-WebAttacks": "Thursday",
        "Thursday-WorkingHours-Afternoon-Infilteration": "Thursday",
        "Friday-WorkingHours-Morning": "Friday",
        "Friday-WorkingHours-Afternoon-PortScan": "Friday",
        "Friday-WorkingHours-Afternoon-DDos": "Friday",
    }
    for stem, day in DAY_OF_STEM.items():
        assert expected[stem.removesuffix(".pcap_ISCX")] == day


def test_days_of_maps_and_rejects_unknown() -> None:
    stems = [Path(cic_ids2017.FILES[0]).stem, Path(cic_ids2017.FILES[4]).stem]
    assert list(days_of(stems)) == ["Monday", "Thursday"]
    with pytest.raises(ValueError, match="unknown source_file stem"):
        days_of(["Sunday-WorkingHours.pcap_ISCX"])


def test_day_splits_partition_the_days() -> None:
    days = np.array(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"] * 3)
    tr1, te1 = day_split(days, DAY_SPLITS["X1"])
    assert set(days[tr1]) == {"Monday", "Tuesday", "Wednesday"}
    assert set(days[te1]) == {"Thursday", "Friday"}
    tr2, te2 = day_split(days, DAY_SPLITS["X2"])
    assert set(days[tr2]) == {"Monday", "Tuesday", "Wednesday", "Thursday"}
    assert set(days[te2]) == {"Friday"}
    assert np.array_equal(tr1, np.sort(tr1)) and not set(tr1) & set(te1)
    with pytest.raises(ValueError, match="empty side"):
        day_split(np.array(["Monday", "Tuesday"]), DAY_SPLITS["X2"])


def test_round_half_up() -> None:
    assert [round_half_up(x) for x in (0.3, 0.5, 1.5, 2.5, 2.49)] == [0, 1, 2, 3, 2]


def _strata() -> np.ndarray:
    return np.array(["a"] * 50 + ["b"] * 30 + ["c"] * 19 + ["solo"])


def test_partition_is_deterministic_disjoint_and_covers() -> None:
    s = _strata()
    rest, sel = stratified_partition(s, 0.2, seed=3)
    rest2, sel2 = stratified_partition(s, 0.2, seed=3)
    assert np.array_equal(rest, rest2) and np.array_equal(sel, sel2)
    assert not set(rest) & set(sel)
    assert sorted([*rest, *sel]) == list(range(s.size))
    assert np.array_equal(sel, np.sort(sel)) and np.array_equal(rest, np.sort(rest))
    other = stratified_partition(s, 0.2, seed=4)[1]
    assert not np.array_equal(sel, other)


def test_partition_is_stratified_and_a_single_row_stays_in_rest() -> None:
    s = _strata()
    rest, sel = stratified_partition(s, 0.2, seed=0)
    counts = {k: int((s[sel] == k).sum()) for k in ("a", "b", "c", "solo")}
    assert counts == {"a": 10, "b": 6, "c": 4, "solo": 0}  # round_half_up(0.2 * n)
    assert 99 in rest  # the singleton stratum is on the rest side


def test_partition_rejects_bad_fraction() -> None:
    for bad in (0.0, 1.0, -0.1):
        with pytest.raises(ValueError, match="fraction"):
            stratified_partition(_strata(), bad, 0)


def test_subsample_is_exact_proportional_and_deterministic() -> None:
    s = np.array(["a"] * 700 + ["b"] * 290 + ["c"] * 10)
    idx = stratified_subsample(s, 100, seed=1)
    assert idx.size == 100 and np.array_equal(idx, np.sort(idx)) and len(set(idx)) == 100
    assert {k: int((s[idx] == k).sum()) for k in "abc"} == {"a": 70, "b": 29, "c": 1}
    assert np.array_equal(idx, stratified_subsample(s, 100, seed=1))
    assert not np.array_equal(idx, stratified_subsample(s, 100, seed=2))


def test_subsample_largest_remainder_and_overshoot() -> None:
    s = np.array(["a"] * 5 + ["b"] * 5 + ["c"] * 5)
    assert stratified_subsample(s, 7, seed=0).size == 7  # exact 7 although 7/3 is not integral
    assert np.array_equal(stratified_subsample(s, 100, seed=0), np.arange(15))
    with pytest.raises(ValueError, match="n must be"):
        stratified_subsample(s, 0, seed=0)
