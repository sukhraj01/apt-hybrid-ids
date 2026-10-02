from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from apt_ids.data import unsw_nb15 as u
from apt_ids.data.contract import LoaderError
from apt_ids.util.config import DatasetConfig

# The Name column of NUSW-NB15_features.csv as shipped (original spelling, incl. its oddities).
FEATURE_FILE_NAMES = (
    "srcip sport dstip dsport proto state dur sbytes dbytes sttl dttl sloss dloss service Sload "
    "Dload Spkts Dpkts swin dwin stcpb dtcpb smeansz dmeansz trans_depth res_bdy_len Sjit Djit "
    "Stime Ltime Sintpkt Dintpkt tcprtt synack ackdat is_sm_ips_ports ct_state_ttl "
    "ct_flw_http_mthd is_ftp_login ct_ftp_cmd ct_srv_src ct_srv_dst ct_dst_ltm ct_src_ltm "
    "ct_src_dport_ltm ct_dst_sport_ltm ct_dst_src_ltm attack_cat Label"
).split()
FEATURE_FILE_NAMES = tuple("ct_src_ ltm" if n == "ct_src_ltm" else n for n in FEATURE_FILE_NAMES)

_DEFAULT = {
    "srcip": "59.166.0.0",
    "dstip": "149.171.126.6",
    "sport": "1390",
    "dsport": "53",
    "proto": "udp",
    "state": "CON",
    "service": "dns",
}


def _value(col: str) -> str:
    if col in _DEFAULT:
        return _DEFAULT[col]
    if col in u._FLOAT_COLUMNS:
        return "0.5"
    return "1"


def _partition_line(row_id: int, cat: str, label: int, **over: str) -> str:
    vals = {c: _value(c) for c in u.PARTITION_COLUMNS}
    vals.update({"id": str(row_id), "attack_cat": cat, "label": str(label), **over})
    return ",".join(vals[c] for c in u.PARTITION_COLUMNS)


def _raw_line(cat: str, label: int, tag: str = "1", **over: str) -> str:
    vals = {c: _value(c) for c in u.RAW_COLUMNS}
    vals.update({"stime": tag, "attack_cat": cat, "label": str(label), **over})
    return ",".join(vals[c] for c in u.RAW_COLUMNS)


def _write(path: Path, lines: list[str], bom: bool = False, eol: str = "\r\n") -> None:
    data = eol.join(lines) + eol
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + data.encode("utf-8"))


def _features_file(path: Path, names: tuple[str, ...] = FEATURE_FILE_NAMES) -> None:
    rows = ["No.,Name,Type ,Description"]
    for i, n in enumerate(names, start=1):
        rows.append(f'{i},{n},nominal,"it’s the thing"')
    path.write_bytes(("\r\n".join(rows) + "\r\n").encode("cp1252"))


def _partition_dir(
    tmp: Path, train: list[tuple[str, int]], test: list[tuple[str, int]]
) -> DatasetConfig:
    header = ",".join(u.PARTITION_COLUMNS)
    n = 0
    for name, rows in zip(u.PARTITION_FILES, (train, test), strict=True):
        lines = [header]
        for cat, label in rows:
            n += 1
            lines.append(_partition_line(n, cat, label))
        _write(tmp / name, lines, bom=True)
    return DatasetConfig("unsw_nb15", tmp, None, source="partition")


def _raw_dir(tmp: Path, files: list[list[str]]) -> DatasetConfig:
    for k, (name, lines) in enumerate(zip(u.RAW_FILES, files, strict=True)):
        _write(tmp / name, lines, bom=(k == 0))
    _features_file(tmp / u.FEATURES_FILE)
    return DatasetConfig("unsw_nb15", tmp, None, source="raw")


def _four(first: list[str], *rest: list[str]) -> list[list[str]]:
    out = [first, *rest]
    while len(out) < 4:
        out.append([_raw_line("", 0, tag=str(100 + len(out)))])
    return out


# ---- source selector --------------------------------------------------------------------


@pytest.mark.parametrize("source", [None, "", "both", "Partition"])
def test_source_required_and_validated(tmp_path: Path, source: str | None) -> None:
    with pytest.raises(LoaderError, match="source"):
        u.load(DatasetConfig("unsw_nb15", tmp_path, None, source=source), seed=0)


def test_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(LoaderError, match="missing"):
        u.load(DatasetConfig("unsw_nb15", tmp_path, None, source="partition"), seed=0)
    with pytest.raises(LoaderError, match="missing"):
        u.load(DatasetConfig("unsw_nb15", tmp_path, None, source="raw"), seed=0)


# ---- partition --------------------------------------------------------------------------


def test_partition_bom_crlf_header_and_concat_order(tmp_path: Path) -> None:
    cfg = _partition_dir(
        tmp_path, train=[("Normal", 0), ("Generic", 1)], test=[("Exploits", 1), ("Normal", 0)]
    )
    ds = u.load(cfg, seed=0)
    f = ds.frame
    assert list(f["id"]) == [1, 2, 3, 4]
    assert list(f["source_file"].astype(str)) == [
        "UNSW_NB15_training-set",
        "UNSW_NB15_training-set",
        "UNSW_NB15_testing-set",
        "UNSW_NB15_testing-set",
    ]
    assert list(f.columns[:2]) == ["id", "dur"]
    assert list(f.columns[-4:]) == ["attack_type", "attack_category", "label", "source_file"]
    assert ds.label_column == "label" and ds.category_column == "attack_category"
    assert ds.raw_label_column == "attack_type"
    assert ds.natural_positive_rate == pytest.approx(0.5)
    assert str(f["spkts"].dtype) == "int64" and str(f["dur"].dtype) == "float64"


def test_partition_metadata_and_feature_columns(tmp_path: Path) -> None:
    ds = u.load(_partition_dir(tmp_path, [("Normal", 0)], [("DoS", 1)]), seed=0)
    assert ds.metadata_columns == ("source_file", "id")
    feats = ds.feature_columns()
    assert "source_file" not in feats and "id" not in feats
    assert "attack_type" not in feats and "attack_category" not in feats and "label" not in feats
    assert len(feats) == 42


def test_partition_wrong_header_raises(tmp_path: Path) -> None:
    cfg = _partition_dir(tmp_path, [("Normal", 0)], [("DoS", 1)])
    p = tmp_path / u.PARTITION_FILES[0]
    p.write_bytes(p.read_bytes().replace(b"dur,", b"duration,", 1))
    with pytest.raises(LoaderError, match="header"):
        u.load(cfg, seed=0)


def test_partition_wrong_field_count_names_line(tmp_path: Path) -> None:
    cfg = _partition_dir(tmp_path, [("Normal", 0), ("Normal", 0)], [("DoS", 1)])
    p = tmp_path / u.PARTITION_FILES[0]
    lines = p.read_bytes().decode("utf-8-sig").split("\r\n")
    lines[2] = lines[2].rsplit(",", 1)[0]
    _write(p, [x for x in lines if x], bom=True)
    with pytest.raises(LoaderError, match="line 3"):
        u.load(cfg, seed=0)


def test_partition_numeric_garbage_raises(tmp_path: Path) -> None:
    cfg = _partition_dir(tmp_path, [("Normal", 0)], [("DoS", 1)])
    p = tmp_path / u.PARTITION_FILES[1]
    lines = p.read_bytes().decode("utf-8-sig").split("\r\n")
    lines[1] = _partition_line(2, "DoS", 1, spkts="abc")
    _write(p, [x for x in lines if x], bom=True)
    with pytest.raises(LoaderError, match="spkts"):
        u.load(cfg, seed=0)


# ---- raw: names, header, encoding ---------------------------------------------------------


def test_features_file_cp1252_and_name_mapping(tmp_path: Path) -> None:
    p = tmp_path / "f.csv"
    _features_file(p)
    assert b"\x92" in p.read_bytes()  # the cp1252 right single quote
    assert u.read_features_names(p) == u.RAW_COLUMNS
    assert u.canonical_raw_name("ct_src_ ltm") == "ct_src_ltm"
    assert u.canonical_raw_name("Sload") == "sload"
    assert u.canonical_raw_name("smeansz") == "smean"
    assert u.canonical_raw_name("res_bdy_len") == "response_body_len"
    assert u.canonical_raw_name("Sintpkt") == "sinpkt"
    assert u.canonical_raw_name("Label") == "label"


def test_features_file_unexpected_names_raise(tmp_path: Path) -> None:
    p = tmp_path / "f.csv"
    _features_file(p, FEATURE_FILE_NAMES[:-1] + ("Lbl",))
    with pytest.raises(LoaderError, match="differ"):
        u.read_features_names(p)
    _features_file(p, FEATURE_FILE_NAMES[:-1])
    with pytest.raises(LoaderError):
        u.read_features_names(p)


def test_raw_names_cover_partition_features() -> None:
    # Every partition feature except id and rate exists in the raw files under the same name.
    part = set(u.PARTITION_COLUMNS) - {"id", "rate", "attack_cat", "label"}
    assert part <= set(u.RAW_COLUMNS)
    assert set(u.RAW_COLUMNS) - part - {"attack_cat", "label"} == set(u.IDENTIFIER_COLUMNS)


def test_raw_headerless_bom_and_columns(tmp_path: Path) -> None:
    cfg = _raw_dir(
        tmp_path,
        _four([_raw_line("", 0, "1"), _raw_line(" Fuzzers", 1, "2")], [_raw_line("DoS", 1, "3")]),
    )
    ds = u.load(cfg, seed=0)
    f = ds.frame
    assert len(f) == 5  # 2 + 1 rows, plus one distinct filler row in each of files 3 and 4
    assert list(f.columns) == [
        *u.RAW_COLUMNS[:-2],
        "attack_type",
        "attack_category",
        "label",
        "source_file",
    ]
    assert f["srcip"].astype(str).iloc[0] == "59.166.0.0"  # BOM of file 1 stripped
    assert list(f["source_file"].astype(str).unique()) == [Path(n).stem for n in u.RAW_FILES]
    assert ds.metadata_columns == ("source_file", *u.IDENTIFIER_COLUMNS)  # Q7 decided
    feats = ds.feature_columns()
    assert "source_file" not in feats and "id" not in feats
    for col in u.IDENTIFIER_COLUMNS:
        assert col in f.columns  # still in the frame ...
        assert col not in feats  # ... but never a model feature
    assert len(feats) == 41  # 47 raw features minus the six identifiers


def test_raw_dtypes_blank_numeric_hex_ports(tmp_path: Path) -> None:
    lines = [
        _raw_line("", 0, "1", ct_ftp_cmd=" ", sport="0x000b", dsport="-"),
        _raw_line("", 0, "2"),
    ]
    f = u.load(_raw_dir(tmp_path, _four(lines)), seed=0).frame
    assert f["ct_ftp_cmd"].isna().tolist()[:2] == [True, False]
    assert str(f["ct_ftp_cmd"].dtype) == "float64"
    assert str(f["spkts"].dtype) == "int64"
    assert list(f["sport"].astype(str))[:2] == ["0x000b", "1390"]
    assert list(f["dsport"].astype(str))[:2] == ["-", "53"]


def test_raw_wrong_field_count_names_line(tmp_path: Path) -> None:
    lines = [_raw_line("", 0, "1"), _raw_line("", 0, "2").rsplit(",", 1)[0]]
    with pytest.raises(LoaderError, match="line 2"):
        u.load(_raw_dir(tmp_path, _four(lines)), seed=0)


# ---- raw: boundary rule -------------------------------------------------------------------


def test_boundary_identical_line_dropped_and_counted(tmp_path: Path) -> None:
    a, b, c = _raw_line("", 0, "1"), _raw_line("", 0, "2"), _raw_line("DoS", 1, "3")
    cfg = _raw_dir(tmp_path, [[a, b], [b, c], [c, a], [_raw_line("", 0, "9")]])
    rr = u.read_raw(cfg.raw_dir)
    assert rr.boundary_dropped == 2  # 1->2 and 2->3 repeat; 3->4 does not
    assert list(rr.frame["stime"]) == [1, 2, 3, 1, 9]
    assert list(rr.frame["source_file"].astype(str)) == [
        "UNSW-NB15_1",
        "UNSW-NB15_1",
        "UNSW-NB15_2",
        "UNSW-NB15_3",
        "UNSW-NB15_4",
    ]


def test_boundary_similar_but_not_identical_line_kept(tmp_path: Path) -> None:
    a = _raw_line("", 0, "1")
    near = _raw_line("", 0, "1", dur="0.6")
    cfg = _raw_dir(tmp_path, _four([a], [near, _raw_line("", 0, "5")]))
    rr = u.read_raw(cfg.raw_dir)
    assert rr.boundary_dropped == 0
    assert len(rr.frame) == 1 + 2 + 1 + 1


def test_boundary_ignores_line_terminator_and_bom(tmp_path: Path) -> None:
    a = _raw_line("", 0, "1")
    cfg = _raw_dir(tmp_path, _four([a], [a, _raw_line("", 0, "2")]))
    _write(tmp_path / u.RAW_FILES[1], [a, _raw_line("", 0, "2")], eol="\n")
    assert u.read_raw(tmp_path).boundary_dropped == 1
    assert cfg.source == "raw"


# ---- normalisation ------------------------------------------------------------------------


def test_normalisation_variants_blank_and_attack_type_kept(tmp_path: Path) -> None:
    lines = [
        _raw_line("", 0, "1"),
        _raw_line(" Fuzzers", 1, "2"),
        _raw_line("Backdoors", 1, "3"),
        _raw_line("Reconnaissance ", 1, "4"),
        _raw_line("Worms", 1, "5"),
    ]
    ds = u.load(_raw_dir(tmp_path, _four(lines)), seed=0)
    f = ds.frame
    assert list(f["attack_category"])[:5] == [
        "Normal",
        "Fuzzers",
        "Backdoor",
        "Reconnaissance",
        "Worms",
    ]
    assert list(f["attack_type"].astype(str))[:5] == [
        "",
        " Fuzzers",
        "Backdoors",
        "Reconnaissance ",
        "Worms",
    ]
    assert set(f["attack_category"]) <= set(u.CATEGORIES)
    assert list(f["label"])[:5] == [0, 1, 1, 1, 1]


def test_normalisation_partition_keeps_raw_string(tmp_path: Path) -> None:
    ds = u.load(_partition_dir(tmp_path, [("Normal", 0)], [("Backdoor", 1)]), seed=0)
    assert list(ds.frame["attack_type"].astype(str)) == ["Normal", "Backdoor"]
    assert list(ds.frame["attack_category"]) == ["Normal", "Backdoor"]


def test_blank_with_label_one_raises(tmp_path: Path) -> None:
    with pytest.raises(LoaderError, match="blank"):
        u.load(_raw_dir(tmp_path, _four([_raw_line("", 1, "1")])), seed=0)


def test_unknown_category_raises(tmp_path: Path) -> None:
    with pytest.raises(LoaderError, match="Zeroday"):
        u.load(_raw_dir(tmp_path, _four([_raw_line("Zeroday", 1, "1")])), seed=0)


def test_label_outside_zero_one_raises(tmp_path: Path) -> None:
    with pytest.raises(LoaderError, match="label"):
        u.load(_raw_dir(tmp_path, _four([_raw_line("DoS", 2, "1")])), seed=0)


def test_normalise_category_function() -> None:
    assert u.normalise_category("  Generic ", 1) == "Generic"
    assert u.normalise_category("", 0) == "Normal"
    with pytest.raises(LoaderError):
        u.normalise_category("", 1)


# ---- S0 only ------------------------------------------------------------------------------


@pytest.mark.parametrize("source", ["partition", "raw"])
def test_load_ignores_sample_frac_and_stays_s0(tmp_path: Path, source: str) -> None:
    if source == "partition":
        cfg = _partition_dir(tmp_path, [("Normal", 0)] * 6, [("DoS", 1)] * 4)
    else:
        lines = [_raw_line("" if i % 2 else "DoS", i % 2 ^ 1, str(i)) for i in range(10)]
        cfg = _raw_dir(tmp_path, _four(lines))
    full = u.load(cfg, seed=0)
    sampled_cfg = DatasetConfig(cfg.name, cfg.raw_dir, 0.1, source=cfg.source)
    sampled = u.load(sampled_cfg, seed=1)
    assert len(sampled.frame) == len(full.frame) >= 10
    assert isinstance(full.frame, pd.DataFrame)
    assert list(sampled.frame.index) == list(range(len(sampled.frame)))


def test_raw_identifiers_are_metadata_never_features_never_in_dedupe_key(tmp_path: Path) -> None:
    from apt_ids.preprocess.rows import dedupe_key

    lines = [_raw_line("", 0, "1"), _raw_line("", 0, "2", srcip="10.0.0.1")]
    ds, _ = u.load_raw(_raw_dir(tmp_path, _four(lines)).raw_dir)
    assert set(u.IDENTIFIER_COLUMNS) <= set(ds.metadata_columns)
    assert set(ds.metadata_columns).isdisjoint(ds.feature_columns())
    key = dedupe_key(ds.feature_columns(), ds.label_column)
    assert set(key).isdisjoint(u.IDENTIFIER_COLUMNS)
    # frame column order and values are untouched by the metadata decision
    assert list(ds.frame.columns)[: len(u.RAW_COLUMNS) - 2] == list(u.RAW_COLUMNS[:-2])
