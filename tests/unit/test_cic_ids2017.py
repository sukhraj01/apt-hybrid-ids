"""CIC-IDS2017 loader on synthetic day files (no real data)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from apt_ids.data import cic_ids2017 as c
from apt_ids.data.contract import LoaderError
from apt_ids.util.config import DatasetConfig

U = "�"
# 78 feature names with the two real quirks: a leading space on most names, and one name repeated.
FEATURES = [f" Feature {i}" for i in range(c.N_FEATURES)]
FEATURES[0] = "Feature 0"  # one name without a leading space
FEATURES[56] = FEATURES[34] = " Fwd Header Length"
HEADER = [*FEATURES, " Label"]


def _row(label: str, first: str = "1", second: str = "2") -> str:
    cells = [first, second, *["0"] * (c.N_FEATURES - 2), label]
    return ",".join(cells)


def _write(
    path: Path, rows: list[str], header: list[str] | None = None, crlf: bool = False
) -> None:
    nl = "\r\n" if crlf else "\n"
    path.write_text(nl.join([",".join(header or HEADER), *rows]) + nl, encoding="utf-8")


def _fixture(tmp_path: Path, rows: dict[str, list[str]] | None = None) -> DatasetConfig:
    base = tmp_path / c.RAW_SUBDIR
    base.mkdir()
    default = {name: [_row("BENIGN")] for name in c.FILES}
    default.update(rows or {})
    for name in c.FILES:
        _write(base / name, default[name])
    return DatasetConfig("cic_ids2017", tmp_path, None)


def test_header_strips_surrounding_whitespace_only(tmp_path: Path) -> None:
    p = tmp_path / "f.csv"
    _write(p, [_row("BENIGN")], header=[*HEADER[:-1][:3], *HEADER[3:-1], "  Label  "])
    h = c.read_header(p)
    assert h.stripped[1] == "Feature 1" and h.stripped[0] == "Feature 0"
    assert h.original[1] == " Feature 1"
    assert h.stripped[-1] == "Label"
    assert "Feature 1" in h.names  # internal spaces and case untouched


def test_repeated_header_name_gets_suffix_and_both_columns_kept(tmp_path: Path) -> None:
    _write(tmp_path / "f.csv", [_row("BENIGN")])
    h = c.read_header(tmp_path / "f.csv")
    assert h.names[34] == "Fwd Header Length" and h.names[56] == "Fwd Header Length.1"
    assert len(set(h.names)) == c.N_FIELDS
    assert h.renamed == [(56, "Fwd Header Length", "Fwd Header Length.1")]


def test_collision_after_stripping_is_disambiguated() -> None:
    assert c.mangle_duplicates(["A", "A", "A"]) == ["A", "A.1", "A.2"]
    assert c.mangle_duplicates(["A", "A.1", "A"]) == ["A", "A.1", "A.2"]  # existing name skipped
    assert c.mangle_duplicates(["x", "y"]) == ["x", "y"]


def test_collision_created_by_stripping(tmp_path: Path) -> None:
    hdr = list(HEADER)
    hdr[3], hdr[4] = " Dup", "Dup"
    _write(tmp_path / "f.csv", [_row("BENIGN")], header=hdr)
    h = c.read_header(tmp_path / "f.csv")
    assert h.names[3] == "Dup" and h.names[4] == "Dup.1"


def test_header_wrong_width_or_last_name_raises(tmp_path: Path) -> None:
    _write(tmp_path / "a.csv", [], header=HEADER[:-1])
    with pytest.raises(LoaderError, match="78 fields"):
        c.read_header(tmp_path / "a.csv")
    _write(tmp_path / "b.csv", [], header=[*HEADER[:-1], " Class"])
    with pytest.raises(LoaderError, match="Label"):
        c.read_header(tmp_path / "b.csv")


def test_infinity_and_nan_cells_are_kept(tmp_path: Path) -> None:
    rows = [
        _row("BENIGN", "Infinity", "NaN"),
        _row("BENIGN", "-Infinity", ""),
        _row("BENIGN", "3", "4"),
    ]
    p = tmp_path / "f.csv"
    _write(p, rows)
    df = c.read_file(p)
    assert len(df) == 3
    assert df["Feature 0"].tolist()[:2] == [np.inf, -np.inf]
    assert np.isnan(df["Feature 1"].iloc[0]) and np.isnan(df["Feature 1"].iloc[1])
    assert all(str(df[col].dtype) == "float64" for col in df.columns[: c.N_FEATURES])


def test_float_values_round_trip_exactly(tmp_path: Path) -> None:
    p = tmp_path / "f.csv"
    _write(p, [_row("BENIGN", "0.1", "12345678901")])
    df = c.read_file(p)
    assert df["Feature 0"].iloc[0] == 0.1 and df["Feature 1"].iloc[0] == 12345678901.0


def test_label_with_replacement_char_and_trailing_whitespace(tmp_path: Path) -> None:
    p = tmp_path / "f.csv"
    _write(p, [_row(f"Web Attack {U} XSS"), _row("DoS Hulk "), _row(" BENIGN"), _row("Heartbleed")])
    df = c.read_file(p)
    assert df["attack_type"].tolist() == [f"Web Attack {U} XSS", "DoS Hulk", "BENIGN", "Heartbleed"]
    assert df["attack_category"].tolist() == ["Web Attack-XSS", "DoS Hulk", "Benign", "Heartbleed"]
    assert df["label"].tolist() == [1, 1, 0, 1]


def test_unknown_label_raises_with_code_points(tmp_path: Path) -> None:
    p = tmp_path / "f.csv"
    _write(p, [_row("Web Attack – XSS")])  # an en dash is NOT in the mapping
    with pytest.raises(LoaderError, match="U\\+2013"):
        c.read_file(p)
    _write(p, [_row("Mystery")])
    with pytest.raises(LoaderError, match="unknown CIC-IDS2017 label"):
        c.read_file(p)


def test_mapping_is_complete_over_the_known_labels() -> None:
    assert set(c.LABEL_TO_CATEGORY.values()) == set(c.CATEGORIES)
    assert len(c.CATEGORIES) == 15 and c.CATEGORIES[0] == "Benign"
    for raw in c.LABEL_TO_CATEGORY:
        assert raw == raw.strip()
        assert c.normalise_label(f" {raw}\t") == c.LABEL_TO_CATEGORY[raw]
    table4 = set(
        "Benign|DoS Hulk|PortScan|DDoS|DoS GoldenEye|FTP-Patator|SSH-Patator|DoS slowloris|"
        "DoS Slowhttptest|Bot|Web Attack-Brute Force|Web Attack-XSS|Infiltration".split("|")
    )
    assert table4 <= set(c.CATEGORIES)
    assert set(c.CATEGORIES) - table4 == {"Web Attack-Sql Injection", "Heartbleed"}


def test_load_order_source_file_and_columns(tmp_path: Path) -> None:
    rows = {
        c.FILES[1]: [_row("FTP-Patator", "5", "6"), _row("BENIGN", "7", "8")],
        c.FILES[7]: [_row("DDoS", "9", "9")],
    }
    ds = c.load(_fixture(tmp_path, rows), seed=0)
    f = ds.frame
    stems = [Path(n).stem for n in c.FILES]
    assert f["source_file"].cat.categories.tolist() == stems
    got = f["source_file"].astype(str).tolist()
    assert got == [stems[0], stems[1], stems[1], *stems[2:8]]
    assert f["Feature 0"].tolist()[:3] == [1.0, 5.0, 7.0]  # concatenation order = FILES order
    expected = [n.strip() for n in FEATURES]
    expected[56] = "Fwd Header Length.1"
    assert list(f.columns) == [*expected, "attack_type", "attack_category", "label", "source_file"]
    assert "Fwd Header Length" in f.columns and "Fwd Header Length.1" in f.columns


def test_metadata_feature_columns_label_and_rate(tmp_path: Path) -> None:
    rows = {c.FILES[2]: [_row("DoS Hulk"), _row("BENIGN"), _row("BENIGN")]}
    ds = c.load(_fixture(tmp_path, rows), seed=0)
    assert ds.label_column == "label" and ds.category_column == "attack_category"
    assert ds.raw_label_column == "attack_type" and ds.metadata_columns == ("source_file",)
    feats = ds.feature_columns()
    assert len(feats) == c.N_FEATURES
    assert not {"source_file", "label", "attack_type", "attack_category"} & set(feats)
    assert set(ds.frame["label"]) == {0, 1}
    assert ds.natural_positive_rate == pytest.approx(1 / 10)


def test_load_ignores_sample_frac_and_seed(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path)
    a = c.load(cfg, seed=0).frame
    b = c.load(DatasetConfig("cic_ids2017", tmp_path, 0.002), seed=99).frame
    assert len(a) == len(b) == len(c.FILES)
    assert a.equals(b)


def test_row_with_wrong_field_count_names_line(tmp_path: Path) -> None:
    p = tmp_path / "f.csv"
    _write(p, [_row("BENIGN"), _row("BENIGN").rsplit(",", 1)[0]])
    with pytest.raises(LoaderError, match="line 3"):
        c.read_file(p)


def test_missing_file_and_header_mismatch_raise(tmp_path: Path) -> None:
    cfg = _fixture(tmp_path)
    other = list(HEADER)
    other[5] = " Something Else"
    _write(tmp_path / c.RAW_SUBDIR / c.FILES[3], [_row("BENIGN")], header=other)
    with pytest.raises(LoaderError, match="header differs"):
        c.load(cfg, 0)
    (tmp_path / c.RAW_SUBDIR / c.FILES[4]).unlink()
    with pytest.raises(LoaderError, match="missing CIC-IDS2017 file"):
        c.load(cfg, 0)


def test_crlf_files_load(tmp_path: Path) -> None:
    base = tmp_path / c.RAW_SUBDIR
    base.mkdir()
    for name in c.FILES:
        _write(base / name, [_row("BENIGN")], crlf=True)
    ds = c.load(DatasetConfig("cic_ids2017", tmp_path, None), 0)
    assert len(ds.frame) == len(c.FILES)
