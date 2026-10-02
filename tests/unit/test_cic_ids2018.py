"""CSE-CIC-IDS2018 streaming loader on synthetic day files (no real data)."""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from apt_ids.data import cic_ids2018 as m
from apt_ids.data.contract import LoaderError
from apt_ids.data.sampling import sample_per_file_streaming, stratified_sample
from apt_ids.util.config import DatasetConfig

# 80 common columns: Dst Port, Protocol, Timestamp, 76 more features, Label (78 features in all).
NAMES = ["Dst Port", "Protocol", "Timestamp", *[f"Feat {i}" for i in range(76)], "Label"]
TS = "02/03/2018 08:47:38"
EXTRA_CELLS = ["fid-1", "10.0.0.1", "4444", "10.0.0.2"]


def _cells(
    label: str, port: str = "1", proto: str = "2", ts: str = TS, feat0: str = "0"
) -> list[str]:
    return [port, proto, ts, feat0, *["0"] * 75, label]


def _row(label: str, **kw: str) -> str:
    return ",".join(_cells(label, **kw))


def _write(path: Path, header: list[str], rows: list[str], nl: str = "\n") -> None:
    path.write_bytes((nl.join([",".join(header), *rows]) + nl).encode("utf-8"))


def _fixture(
    tmp_path: Path, rows: dict[str, list[str]] | None = None, **cfg_kw: object
) -> DatasetConfig:
    default = {stem: [_row("Benign")] for stem in m.STEMS}
    default.update(rows or {})
    for name, stem in zip(m.FILES, m.STEMS, strict=True):
        _write(tmp_path / name, NAMES, default[stem])
    return DatasetConfig("cse_cic_ids2018", tmp_path, None, **cfg_kw)  # type: ignore[arg-type]


def _concat(cfg: DatasetConfig, chunk_rows: int) -> pd.DataFrame:
    return pd.concat([c for _, c in m.iter_source_chunks(cfg, chunk_rows)], ignore_index=True)


def test_files_are_chronological_and_use_on_disk_stems(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path)
    assert [s for s, _ in m.iter_source_chunks(cfg, 5)] == list(m.STEMS)
    assert m.STEMS[3] == "Thuesday-20-02-2018_TrafficForML_CICFlowMeter"  # the bucket's spelling
    days = [s.split("_")[0][-10:] for s in m.STEMS]
    assert days == [
        "14-02-2018", "15-02-2018", "16-02-2018", "20-02-2018", "21-02-2018",
        "22-02-2018", "23-02-2018", "28-02-2018", "01-03-2018", "02-03-2018",
    ]  # fmt: skip


def test_rows_stay_in_file_order_and_chunks_concatenate_to_s0(tmp_path: Path) -> None:
    rows = {
        s: [_row("Benign", port=str(i * 10 + j)) for j in range(7)] for i, s in enumerate(m.STEMS)
    }
    cfg = _fixture(tmp_path, rows)
    ref = _concat(cfg, 1000)
    assert ref["Dst Port"].tolist() == [float(i * 10 + j) for i in range(10) for j in range(7)]
    for size in (1, 2, 3, 7, 10):  # sizes that do and do not divide the 7-row files
        pd.testing.assert_frame_equal(_concat(cfg, size), ref)


def test_extra_columns_dropped_recorded_and_values_stay_aligned(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path)
    tue = tmp_path / m.FILES[3]
    _write(tue, [*m.EXTRA_COLUMNS, *NAMES], [",".join([*EXTRA_CELLS, *_cells("Bot", port="443")])])
    schema = m.read_schema(tmp_path)
    assert schema.headers[m.STEMS[3]].dropped == m.EXTRA_COLUMNS
    assert all(not h.dropped for s, h in schema.headers.items() if s != m.STEMS[3])
    assert len(schema.columns) == m.N_COMMON and len(schema.features) == m.N_FEATURES
    frames = dict(m.iter_source_chunks(cfg, 10))
    tuesday = frames[m.STEMS[3]]
    assert tuesday["Dst Port"].iloc[0] == 443.0 and tuesday["attack_category"].iloc[0] == "Bot"
    assert not set(m.EXTRA_COLUMNS) & set(tuesday.columns)
    assert list(tuesday.columns) == list(frames[m.STEMS[0]].columns)


def test_reordered_common_columns_are_matched_by_name_in_first_file_order(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path)
    swapped = list(NAMES)
    swapped[0], swapped[1] = swapped[1], swapped[0]  # Protocol, Dst Port, ...
    cells = _cells("Benign", port="80", proto="6")
    cells[0], cells[1] = cells[1], cells[0]
    _write(tmp_path / m.FILES[5], swapped, [",".join(cells)])
    schema = m.read_schema(tmp_path)
    assert schema.headers[m.STEMS[5]].reordered and not schema.headers[m.STEMS[0]].reordered
    assert schema.columns == tuple(NAMES)  # the first file's order
    got = dict(m.iter_source_chunks(cfg, 10))[m.STEMS[5]]
    assert got["Dst Port"].iloc[0] == 80.0 and got["Protocol"].iloc[0] == 6.0
    assert list(got.columns) == list(dict(m.iter_source_chunks(cfg, 10))[m.STEMS[0]].columns)


def test_header_names_are_stripped_of_whitespace_only(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path)
    spaced = [f" {n} " if i in (0, 5, 79) else n for i, n in enumerate(NAMES)]
    _write(tmp_path / m.FILES[2], spaced, [_row("Bot")])
    schema = m.read_schema(tmp_path)
    assert schema.headers[m.STEMS[2]].original[0] == " Dst Port "
    assert schema.headers[m.STEMS[2]].stripped == tuple(NAMES)
    assert dict(m.iter_source_chunks(cfg, 10))[m.STEMS[2]]["attack_category"].iloc[0] == "Bot"


@pytest.mark.parametrize(
    ("mutate", "match"),
    [
        (lambda h: [*h, "Surprise"], "unexpected columns"),
        (lambda h: h[:-2] + ["Label"], "common columns"),  # drops 'Feat 75'
        (lambda h: [*h[:5], h[4], *h[6:]], "duplicated"),
        (lambda h: [n.lower() if n == "Timestamp" else n for n in h], "common columns"),
    ],
)
def test_bad_headers_raise(
    tmp_path: Path, mutate: Callable[[list[str]], list[str]], match: str
) -> None:
    _fixture(tmp_path)
    hdr = mutate(list(NAMES))
    width = len(hdr)
    _write(tmp_path / m.FILES[7], hdr, [",".join(["0"] * (width - 1) + ["Benign"])])
    with pytest.raises(LoaderError, match=match):
        m.read_schema(tmp_path)


def test_missing_file_raises(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path)
    (tmp_path / m.FILES[4]).unlink()
    with pytest.raises(LoaderError, match="missing"):
        next(m.iter_source_chunks(cfg, 10))


def test_repeated_header_lines_are_dropped_counted_and_span_chunks(tmp_path: Path) -> None:
    header_line = ",".join(NAMES)
    rows = {
        m.STEMS[2]: [_row("Benign", port="1"), header_line, _row("Bot", port="2"), header_line],
        m.STEMS[8]: [header_line, header_line, _row("Benign", port="3"), header_line],
    }
    cfg = _fixture(tmp_path, rows)
    for size in (1, 2, 3, 100):
        stats = m.StreamStats()
        frames = list(m.iter_source_chunks(cfg, size, stats=stats))
        assert stats.header_artifacts[m.STEMS[2]] == 2
        assert stats.header_artifacts[m.STEMS[8]] == 3
        assert stats.header_artifacts[m.STEMS[0]] == 0
        assert stats.rows[m.STEMS[2]] == 2 and stats.rows[m.STEMS[8]] == 1
        assert sum(len(c) for _, c in frames) == 8 + 2 + 1  # 8 other files x 1 row
    got = _concat(cfg, 2)
    assert "Label" not in set(got["attack_type"].astype(str))  # an artifact never becomes a row
    ds = m.load(cfg, 0)
    assert len(ds.frame) == 11


def test_header_artifact_with_crlf_is_recognised(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path)
    header_line = ",".join(NAMES)
    path = tmp_path / m.FILES[1]
    path.write_bytes(
        "\r\n".join([header_line, _row("Benign"), header_line, _row("Bot")]).encode() + b"\r\n"
    )
    stats = m.StreamStats()
    got = pd.concat([c for _, c in m.iter_source_chunks(cfg, 2, stats=stats)])
    assert stats.header_artifacts[m.STEMS[1]] == 1 and stats.rows[m.STEMS[1]] == 2
    assert len(got) == 9 + 2


def test_mixed_crlf_and_lf_parse_identically_to_lf(tmp_path: Path) -> None:
    rows = [_row("Benign", port="5"), _row("Bot", port="6"), _row("Benign", port="7")] * 3
    lf_dir, mixed_dir = tmp_path / "lf", tmp_path / "mixed"
    lf_dir.mkdir()
    mixed_dir.mkdir()
    lf = _fixture(lf_dir, {m.STEMS[3]: rows})
    mixed = _fixture(mixed_dir, {m.STEMS[3]: rows})
    lines = [",".join(NAMES), *rows]
    text = "".join(ln + ("\r\n" if i % 2 else "\n") for i, ln in enumerate(lines))
    (mixed_dir / m.FILES[3]).write_bytes(text.encode())
    (mixed_dir / m.FILES[9]).write_bytes(
        ("\r\n".join([",".join(NAMES), _row("Benign")]) + "\r\n").encode()  # all CRLF
    )
    pd.testing.assert_frame_equal(_concat(mixed, 4), _concat(lf, 4))
    last = dict(m.iter_source_chunks(mixed, 4))[m.STEMS[9]]
    assert last["attack_category"].iloc[0] == "Benign"  # no trailing '\r' left in the label


def test_file_without_final_newline_still_parses(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path)
    (tmp_path / m.FILES[0]).write_bytes((",".join(NAMES) + "\n" + _row("Bot")).encode())
    assert dict(m.iter_source_chunks(cfg, 5))[m.STEMS[0]]["attack_category"].tolist() == ["Bot"]


def test_timestamp_is_a_string_and_metadata(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path, {m.STEMS[0]: [_row("Benign", ts="02/03/2018 08:47:38")]})
    ds = m.load(cfg, 0)
    assert ds.frame["Timestamp"].iloc[0] == "02/03/2018 08:47:38"  # day-first, not parsed
    assert pd.api.types.is_string_dtype(ds.frame["Timestamp"])
    assert ds.metadata_columns == ("Timestamp", "source_file")
    assert "Timestamp" not in ds.feature_columns()


def test_feature_columns_exclude_metadata_label_and_categories(tmp_path: Path) -> None:
    ds = m.load(_fixture(tmp_path), 0)
    feats = ds.feature_columns()
    assert len(feats) == m.N_FEATURES == 78
    assert feats == [c for c in NAMES if c not in ("Timestamp", "Label")]
    assert not {"Timestamp", "source_file", "attack_type", "attack_category", "label"} & set(feats)
    assert list(ds.frame.columns[m.N_FEATURES :]) == [
        "Timestamp", "attack_type", "attack_category", "label", "source_file",
    ]  # fmt: skip
    assert ds.label_column == "label" and ds.category_column == "attack_category"
    assert ds.raw_label_column == "attack_type"
    assert all(ds.frame[c].dtype == np.float64 for c in feats)


def test_nan_and_infinity_are_kept_not_cleaned(tmp_path: Path) -> None:
    rows = [
        _row("Benign", feat0="Infinity"),
        _row("Benign", feat0="-Infinity"),
        _row("Benign", feat0="NaN"),
        _row("Benign", feat0=""),
        _row("Benign", feat0="0.1"),
    ]
    got = _concat(_fixture(tmp_path, {m.STEMS[0]: rows}), 2)
    f0 = got["Feat 0"].iloc[:5].to_numpy()
    assert f0[0] == np.inf and f0[1] == -np.inf and np.isnan(f0[2]) and np.isnan(f0[3])
    assert f0[4] == 0.1  # round-trip parse: the exact double nearest 0.1


def test_labels_are_stripped_mapped_and_binary(tmp_path: Path) -> None:
    rows = [
        _row("Benign"),
        _row("DDOS attack-LOIC-UDP"),
        _row("Brute Force -Web"),
        _row("Infilteration"),
        _row("SQL Injection"),
    ]
    got = _concat(_fixture(tmp_path, {m.STEMS[0]: rows}), 100).iloc[:5]
    assert got["attack_type"].astype(str).tolist() == [
        "Benign", "DDOS attack-LOIC-UDP", "Brute Force -Web", "Infilteration", "SQL Injection",
    ]  # fmt: skip
    assert got["attack_category"].astype(str).tolist() == [
        "Benign", "DoS attacks-LOIC-UDP", "Brute Force-Web", "Infilteration", "SQL Injection",
    ]  # fmt: skip
    assert got["label"].tolist() == [0, 1, 1, 1, 1]
    assert got["label"].dtype == np.int64


def test_label_with_surrounding_whitespace_is_stripped(tmp_path: Path) -> None:
    got = _concat(_fixture(tmp_path, {m.STEMS[0]: [_row(" Bot "), _row("Benign\t")]}), 100)
    assert got["attack_type"].astype(str).iloc[:2].tolist() == ["Bot", "Benign"]


def test_every_mapped_label_is_in_the_category_list_and_benign_is_code_zero() -> None:
    assert set(m.LABEL_TO_CATEGORY.values()) == set(m.CATEGORIES)
    assert len(m.RAW_LABELS) == 15 and len(m.CATEGORIES) == 15
    assert m.RAW_LABELS[0] == "Benign" and m.CATEGORIES[0] == "Benign"


def test_unknown_label_raises_with_file_and_label(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path, {m.STEMS[6]: [_row("Benign"), _row("Brute Force – XSS")]})
    with pytest.raises(LoaderError, match="unknown CSE-CIC-IDS2018 label.*Brute Force – XSS"):
        _concat(cfg, 10)
    with pytest.raises(LoaderError, match="unknown"):  # also when only the label is read
        list(m.iter_source_chunks(cfg, 10, columns=["attack_category"]))


def test_missing_label_raises(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path, {m.STEMS[0]: [_row("")]})
    with pytest.raises(LoaderError, match="missing Label"):
        _concat(cfg, 10)


def test_wrong_record_width_raises_with_line_number(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path, {m.STEMS[0]: [_row("Benign"), _row("Benign") + ",1", _row("Bot")]})
    with pytest.raises(LoaderError, match=r"line 3: expected 80 fields"):
        _concat(cfg, 10)


def test_unparsable_number_raises(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path, {m.STEMS[0]: [_row("Benign", feat0="abc")]})
    with pytest.raises(LoaderError, match="cannot parse"):
        _concat(cfg, 10)


def test_label_only_read_parses_only_the_label_column(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path, {m.STEMS[0]: [_row("Benign", feat0="abc"), _row("Bot", feat0="x")]})
    chunks = list(m.iter_source_chunks(cfg, 10, columns=["attack_category"]))
    first = chunks[0][1]
    assert list(first.columns) == ["attack_category"]
    assert first["attack_category"].astype(str).tolist() == ["Benign", "Bot"]
    with pytest.raises(LoaderError, match="unknown column"):
        next(m.iter_source_chunks(cfg, 10, columns=["nope"]))
    cols = ["Dst Port", "label", "Timestamp"]  # Feat 0 (the bad cells) is not needed, so not parsed
    assert list(next(m.iter_source_chunks(cfg, 10, columns=cols))[1].columns) == cols


@pytest.mark.parametrize("bad", [0, -1, True, 2.5])
def test_bad_chunk_rows_raises(tmp_path: Path, bad: object) -> None:
    cfg = _fixture(tmp_path)
    with pytest.raises(LoaderError, match="chunk_rows"):
        next(m.iter_source_chunks(cfg, bad))  # type: ignore[arg-type]


def test_load_is_the_concatenation_with_source_file_and_rate(tmp_path: Path) -> None:
    rows = {
        m.STEMS[0]: [_row("Benign"), _row("Bot")],
        m.STEMS[9]: [_row("Bot"), _row("Bot"), _row("Benign")],
    }
    cfg = _fixture(tmp_path, rows)
    ds = m.load(cfg, seed=0)
    f = ds.frame
    assert len(f) == 2 + 8 + 3
    assert f["source_file"].astype(str).value_counts().to_dict() == {
        **{s: 1 for s in m.STEMS[1:9]}, m.STEMS[0]: 2, m.STEMS[9]: 3,
    }  # fmt: skip
    assert list(f["source_file"].cat.categories) == list(m.STEMS)
    assert f["source_file"].astype(str).is_monotonic_increasing is False  # stems are not sorted
    assert f.index.equals(pd.RangeIndex(len(f)))
    assert ds.natural_positive_rate == pytest.approx(float(f["label"].mean()))
    pd.testing.assert_frame_equal(f.drop(columns="source_file"), _concat(cfg, 3))


def test_load_ignores_sample_frac_and_seed(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path)
    a = m.load(dataclasses.replace(cfg, sample_frac=0.002), seed=1).frame
    b = m.load(cfg, seed=2).frame
    pd.testing.assert_frame_equal(a, b)
    assert len(a) == 10


def test_memory_guard_raises_with_estimate_and_pointer(tmp_path: Path) -> None:
    rows = {s: [_row("Benign", port=str(j)) for j in range(300)] for s in m.STEMS}
    cfg = _fixture(tmp_path, rows, max_memory_gib=1e-6)
    est_rows, peak = m.estimate_load_bytes(cfg)
    assert 0.8 * 3000 <= est_rows <= 1.25 * 3000
    assert peak == est_rows * m.BYTES_PER_ROW * 2
    with pytest.raises(LoaderError) as err:
        m.load(cfg, 0)
    msg = str(err.value)
    assert "GiB" in msg and f"{est_rows:,}" in msg and "max_memory_gib=1e-06" in msg
    assert "sample_per_file_streaming" in msg
    ok = dataclasses.replace(cfg, max_memory_gib=1.0)  # the same data loads under a sane limit
    assert len(m.load(ok, 0).frame) == 3000


def test_memory_guard_scales_with_the_full_dataset_size() -> None:
    # About 16.2M rows x 712 B x 2 is about 21 GiB: the default 6 GiB limit must refuse it.
    assert 16_233_002 * m.BYTES_PER_ROW * 2 > DatasetConfig.max_memory_gib * 2**30


def test_streaming_sampler_equals_in_memory_sampler_row_for_row(tmp_path: Path) -> None:
    labels = ["Benign", "Bot", "Infilteration", "SQL Injection", "Brute Force -Web"]
    rng = np.random.default_rng(0)
    rows = {
        s: [
            _row(str(rng.choice(labels, p=[0.6, 0.2, 0.1, 0.06, 0.04])), port=str(j))
            for j in range(int(rng.integers(30, 70)))
        ]
        for s in m.STEMS
    }
    header = ",".join(NAMES)
    rows[m.STEMS[2]].insert(11, header)  # an artifact in the middle of a file
    cfg = _fixture(tmp_path, rows)
    full = m.load(cfg, 0).frame
    for rounding in ("half_up", "half_even"):
        want = stratified_sample(
            full,
            "attack_category",
            0.4,
            3,
            within="source_file",
            rounding=rounding,  # type: ignore[arg-type]
        )
        for size in (1, 4, 13, 1000):
            got = sample_per_file_streaming(
                m.chunk_source(cfg, size),
                "attack_category",
                0.4,
                3,
                rounding,  # type: ignore[arg-type]
            )
            pd.testing.assert_frame_equal(got.frame, want.frame)
            assert got.counts == want.counts and got.dropped == want.dropped
    assert got.cell_sizes == {
        k: int(n)
        for k, n in full.groupby(["source_file", "attack_category"], observed=True).size().items()
        if n
    }


def test_stream_counts_are_as_expected(tmp_path: Path) -> None:
    rows = {m.STEMS[0]: [_row("Benign")] * 25 + [_row("Bot")] * 5, m.STEMS[1]: [_row("Bot")] * 5}
    cfg = _fixture(tmp_path, rows)
    got = sample_per_file_streaming(m.chunk_source(cfg, 6), "attack_category", 0.2, 0)
    assert got.counts[(m.STEMS[0], "Benign")] == 5 and got.counts[(m.STEMS[0], "Bot")] == 1
    assert got.counts[(m.STEMS[1], "Bot")] == 1
    assert len(got.frame) == sum(got.counts.values())
