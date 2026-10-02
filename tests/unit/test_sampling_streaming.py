"""select_cell_positions and the streaming samplers: equivalence with stratified_sample."""

from __future__ import annotations

import logging
from collections.abc import Iterator, Sequence

import numpy as np
import pandas as pd
import pytest

from apt_ids.data.contract import LoaderError
from apt_ids.data.sampling import (
    ChunkSource,
    sample_global_streaming,
    sample_per_file_streaming,
    sample_streaming_seeds,
    select_cell_positions,
    stratified_sample,
)

CLASSES = ["a", "b", "c", "d", "e"]


def test_select_cell_positions_basic_properties() -> None:
    pos = select_cell_positions(3, "f1", "a", 50, 12)
    assert len(pos) == 12 and len(set(pos.tolist())) == 12
    assert pos.tolist() == sorted(pos.tolist()) and 0 <= pos.min() and pos.max() < 50
    assert pos.dtype == np.int64
    assert select_cell_positions(3, "f1", "a", 50, 50).tolist() == list(range(50))
    assert select_cell_positions(3, "f1", "a", 50, 0).tolist() == []
    assert select_cell_positions(3, "f1", "a", 0, 0).tolist() == []


def test_select_cell_positions_golden_values_are_stable_across_processes() -> None:
    # Pinned: the seed comes from SHA-256 of a canonical byte string, never from hash(). If these
    # change, every sampled row set changes (DEV-18 Amendment 3).
    assert select_cell_positions(0, "f1", "a", 100, 5).tolist() == [10, 38, 76, 86, 97]
    assert select_cell_positions(7, None, "Benign", 1000, 4).tolist() == [27, 198, 547, 992]


def test_select_cell_positions_depends_on_seed_group_and_class_only() -> None:
    base = select_cell_positions(1, "f1", "a", 1000, 20).tolist()
    assert base == select_cell_positions(1, "f1", "a", 1000, 20).tolist()
    for other in (
        select_cell_positions(2, "f1", "a", 1000, 20),
        select_cell_positions(1, "f2", "a", 1000, 20),
        select_cell_positions(1, "f1", "b", 1000, 20),
        select_cell_positions(1, None, "a", 1000, 20),
    ):
        assert other.tolist() != base
    assert select_cell_positions(1, 5, "a", 1000, 20).tolist() == (
        select_cell_positions(1, "5", "a", 1000, 20).tolist()
    )  # group and class enter as str


def test_select_cell_positions_is_cheap_for_a_huge_cell() -> None:
    pos = select_cell_positions(0, "big", "Benign", 7_372_557, 14_745)
    assert len(pos) == 14_745 and pos.max() < 7_372_557


@pytest.mark.parametrize(
    "args",
    [(-1, "f", "a", 10, 1), (True, "f", "a", 10, 1), (0, "f", "a", 10, 11), (0, "f", "a", 10, -1)],
)
def test_select_cell_positions_rejects_bad_arguments(args: tuple[object, ...]) -> None:
    with pytest.raises(LoaderError):
        select_cell_positions(*args)  # type: ignore[arg-type]


def _frame(rng: np.random.Generator, n_files: int = 4) -> pd.DataFrame:
    parts = []
    for i in range(n_files):
        n = int(rng.integers(1, 45))
        cls = rng.choice(CLASSES, size=n, p=[0.5, 0.25, 0.12, 0.08, 0.05])
        parts.append(pd.DataFrame({"src": f"file{i}", "cls": cls}))
    f = pd.concat(parts, ignore_index=True)
    f["x"] = rng.normal(size=len(f))
    f["cls"] = pd.Categorical(f["cls"], categories=CLASSES)
    f["src"] = pd.Categorical(f["src"], categories=[f"file{i}" for i in range(n_files)])
    return f


class Source:
    """A chunk source over an in-memory frame that records which columns each pass asked for."""

    def __init__(self, frame: pd.DataFrame, size: int) -> None:
        self.frame, self.size, self.requests = frame, size, []  # type: ignore[var-annotated]

    def __call__(self, columns: Sequence[str] | None) -> Iterator[tuple[str, pd.DataFrame]]:
        self.requests.append(None if columns is None else list(columns))
        for name in self.frame["src"].cat.categories:
            part = self.frame[self.frame["src"] == name].drop(columns="src")
            for start in range(0, len(part), self.size):
                chunk = part.iloc[start : start + self.size]
                yield str(name), chunk if columns is None else chunk[list(columns)]


@pytest.mark.parametrize("rng_seed", range(6))
@pytest.mark.parametrize("size", [1, 2, 3, 5, 7, 1000])
@pytest.mark.parametrize("rounding", ["half_up", "half_even"])
def test_per_file_streaming_equals_stratified_sample_row_for_row(
    rng_seed: int, size: int, rounding: str
) -> None:
    frame = _frame(np.random.default_rng(rng_seed))
    want = stratified_sample(frame, "cls", 0.4, 5, within="src", rounding=rounding)  # type: ignore[arg-type]
    src = Source(frame, size)
    got = sample_per_file_streaming(src, "cls", 0.4, 5, rounding)  # type: ignore[arg-type]
    expected = want.frame.drop(columns="src")
    pd.testing.assert_frame_equal(got.frame[list(expected.columns)], expected, check_dtype=True)
    assert got.counts == want.counts and got.dropped == want.dropped
    assert list(got.frame["source_file"].cat.categories) == list(frame["src"].cat.categories)
    assert got.frame["source_file"].astype(str).tolist() == want.frame["src"].astype(str).tolist()
    assert src.requests == [["cls"], None]  # pass 1 reads only the label column


@pytest.mark.parametrize("rng_seed", range(4))
@pytest.mark.parametrize("size", [1, 3, 7, 1000])
def test_global_streaming_equals_stratified_sample_without_within(rng_seed: int, size: int) -> None:
    frame = _frame(np.random.default_rng(100 + rng_seed))
    want = stratified_sample(frame, "cls", 0.3, 2)
    got = sample_global_streaming(Source(frame, size), "cls", 0.3, 2)
    pd.testing.assert_frame_equal(got.frame[["cls", "x"]], want.frame[["cls", "x"]])
    assert got.counts == want.counts and got.dropped == want.dropped


def test_cells_spanning_chunk_boundaries_and_non_dividing_sizes() -> None:
    # One file of 23 rows of one class (a cell larger than any chunk), then a 5-row file.
    frame = pd.DataFrame(
        {"src": ["f0"] * 23 + ["f1"] * 5, "cls": ["a"] * 23 + ["a"] * 3 + ["b"] * 2, "x": range(28)}
    )
    frame["src"] = pd.Categorical(frame["src"], categories=["f0", "f1"])
    want = stratified_sample(frame, "cls", 0.5, 9, within="src")
    for size in (1, 2, 4, 6, 22, 23, 24):
        got = sample_per_file_streaming(Source(frame, size), "cls", 0.5, 9)
        assert got.frame["x"].tolist() == want.frame["x"].tolist()
        assert got.frame.index.tolist() == want.frame.index.tolist()


def test_result_is_in_file_order_with_original_positions_as_index() -> None:
    frame = _frame(np.random.default_rng(11))
    got = sample_per_file_streaming(Source(frame, 3), "cls", 0.5, 1).frame
    assert got.index.is_monotonic_increasing and got.index.is_unique
    pd.testing.assert_series_equal(
        got["x"], frame.loc[got.index, "x"], check_names=False, check_index=True
    )


def test_many_seeds_in_one_read_equal_the_single_seed_calls() -> None:
    frame = _frame(np.random.default_rng(21))
    src = Source(frame, 4)
    many = sample_streaming_seeds(src, "cls", 0.4, [0, 1, 2, 3])
    assert src.requests == [["cls"], None]  # two reads for four seeds
    for seed in (0, 1, 2, 3):
        one = sample_per_file_streaming(Source(frame, 4), "cls", 0.4, seed)
        pd.testing.assert_frame_equal(many[seed].frame, one.frame)
        assert many[seed].counts == one.counts
    assert many[0].frame.index.tolist() != many[1].frame.index.tolist()
    g = sample_streaming_seeds(Source(frame, 4), "cls", 0.4, [5], per_file=False)[5]
    pd.testing.assert_frame_equal(
        g.frame, sample_global_streaming(Source(frame, 4), "cls", 0.4, 5).frame
    )


def test_counts_do_not_depend_on_the_seed_and_report_cell_sizes() -> None:
    frame = _frame(np.random.default_rng(31))
    a = sample_per_file_streaming(Source(frame, 5), "cls", 0.4, 1)
    b = sample_per_file_streaming(Source(frame, 5), "cls", 0.4, 2)
    assert a.counts == b.counts and a.cell_sizes == b.cell_sizes
    sizes = frame.groupby(["src", "cls"], observed=True).size()
    assert a.cell_sizes == {(str(s), str(c)): int(n) for (s, c), n in sizes.items()}
    assert set(a.counts) | set(a.dropped) == set(a.cell_sizes)


def test_every_row_kept_when_frac_is_one() -> None:
    frame = _frame(np.random.default_rng(41))
    got = sample_per_file_streaming(Source(frame, 6), "cls", 1.0, 0).frame
    assert got["x"].tolist() == frame["x"].tolist()


def test_all_cells_dropped_returns_an_empty_frame_with_the_columns() -> None:
    frame = _frame(np.random.default_rng(51))
    got = sample_per_file_streaming(Source(frame, 6), "cls", 0.001, 0)
    assert len(got.frame) == 0 and got.counts == {} and len(got.dropped) == len(got.cell_sizes)
    assert {"cls", "x", "source_file"} <= set(got.frame.columns)


def test_streaming_validation_errors() -> None:
    frame = _frame(np.random.default_rng(61))
    with pytest.raises(LoaderError, match="frac"):
        sample_per_file_streaming(Source(frame, 3), "cls", 0, 0)
    with pytest.raises(LoaderError, match="rounding"):
        sample_per_file_streaming(Source(frame, 3), "cls", 0.5, 0, "floor")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="seed"):
        sample_per_file_streaming(Source(frame, 3), "cls", 0.5, -1)
    with pytest.raises(LoaderError, match="at least one seed"):
        sample_streaming_seeds(Source(frame, 3), "cls", 0.5, [])
    with pytest.raises(LoaderError, match="no chunks"):
        sample_per_file_streaming(lambda cols: iter(()), "cls", 0.5, 0)
    nan_frame = frame.copy()
    nan_frame["cls"] = nan_frame["cls"].astype(object)
    nan_frame.loc[0, "cls"] = None
    with pytest.raises(LoaderError, match="missing"):
        sample_per_file_streaming(Source(nan_frame, 3), "cls", 0.5, 0)
    clash = frame.assign(source_file="x")
    with pytest.raises(LoaderError, match="already have"):
        sample_per_file_streaming(Source(clash, 3), "cls", 0.5, 0)


def test_a_source_that_changes_between_passes_is_detected() -> None:
    frame = _frame(np.random.default_rng(71))
    calls = {"n": 0}

    def shifting(columns: Sequence[str] | None) -> Iterator[tuple[str, pd.DataFrame]]:
        calls["n"] += 1
        data = frame if calls["n"] == 1 else frame.iloc[:-1].assign()
        yield from Source(data, 4)(columns)

    src: ChunkSource = shifting
    with pytest.raises(LoaderError, match="source changed|did not count"):
        sample_per_file_streaming(src, "cls", 0.5, 0)


def test_dropped_cells_are_reported_once_per_call_at_info(caplog: pytest.LogCaptureFixture) -> None:
    frame = _frame(np.random.default_rng(81))
    with caplog.at_level(logging.DEBUG, logger="apt_ids.data.sampling"):
        res = stratified_sample(frame, "cls", 0.02, 0, within="src")
        records = [r for r in caplog.records if r.name == "apt_ids.data.sampling"]
        assert len(res.dropped) > 5 and len(records) == 1
        assert records[0].levelno == logging.INFO
        assert f"dropped {len(res.dropped)} cell(s)" in records[0].getMessage()
        assert "first 5" in records[0].getMessage()
        caplog.clear()
        stream = sample_per_file_streaming(Source(frame, 4), "cls", 0.02, 0)
        records = [r for r in caplog.records if r.name == "apt_ids.data.sampling"]
        assert (
            len(records) == 1
            and f"dropped {len(stream.dropped)} cell(s)" in records[0].getMessage()
        )
        caplog.clear()
        stratified_sample(frame, "cls", 1.0, 0)  # nothing dropped: nothing logged
        assert not [r for r in caplog.records if r.name == "apt_ids.data.sampling"]
