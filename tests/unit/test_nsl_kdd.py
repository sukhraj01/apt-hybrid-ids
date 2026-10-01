from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from apt_ids.data import nsl_kdd
from apt_ids.data.contract import LoaderError
from apt_ids.data.sampling import stratified_sample
from apt_ids.util.config import DatasetConfig

_INT_COLS = set(nsl_kdd._INT_FEATURES)
_FLOAT_COLS = set(nsl_kdd._FLOAT_FEATURES)


def _line(label: str, difficulty: int = 15, duration: int = 0) -> str:
    fields: list[str] = []
    for col in nsl_kdd.FEATURE_NAMES:
        if col == "duration":
            fields.append(str(duration))
        elif col in _INT_COLS:
            fields.append("1")
        elif col in _FLOAT_COLS:
            fields.append("0.5")
        else:
            fields.append("tcp" if col == "protocol_type" else "http" if col == "service" else "SF")
    return ",".join([*fields, label, str(difficulty)])


def _write(path: Path, lines: list[str]) -> Path:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _raw_dir(tmp_path: Path, train: list[str], test: list[str]) -> DatasetConfig:
    _write(tmp_path / nsl_kdd.TRAIN_FILE, train)
    _write(tmp_path / nsl_kdd.TEST_FILE, test)
    return DatasetConfig(name="nsl_kdd", raw_dir=tmp_path, sample_frac=None)


def test_reader_happy_path(tmp_path: Path) -> None:
    df = nsl_kdd.read_nsl_kdd_file(_write(tmp_path / "f.txt", [_line("normal"), _line("neptune")]))
    assert list(df.columns) == list(nsl_kdd.RAW_COLUMNS)
    assert len(df.columns) == 43
    assert str(df["duration"].dtype) == "int64"
    assert str(df["serror_rate"].dtype) == "float64"
    assert str(df["difficulty"].dtype) == "int64"
    assert list(df["label"]) == ["normal", "neptune"]


def test_reader_wrong_field_count_names_line(tmp_path: Path) -> None:
    bad = _line("normal").rsplit(",", 1)[0]  # 42 fields
    p = _write(tmp_path / "f.txt", [_line("normal"), _line("back"), bad])
    with pytest.raises(LoaderError, match="line 3"):
        nsl_kdd.read_nsl_kdd_file(p)


def test_reader_header_raises(tmp_path: Path) -> None:
    header = ",".join(nsl_kdd.RAW_COLUMNS)
    with pytest.raises(LoaderError):
        nsl_kdd.read_nsl_kdd_file(_write(tmp_path / "f.txt", [header, _line("normal")]))


def test_reader_bad_dtype_raises(tmp_path: Path) -> None:
    line = _line("normal").replace("0,tcp", "abc,tcp", 1)
    with pytest.raises(LoaderError):
        nsl_kdd.read_nsl_kdd_file(_write(tmp_path / "f.txt", [line]))


def test_reader_missing_file(tmp_path: Path) -> None:
    with pytest.raises(LoaderError):
        nsl_kdd.read_nsl_kdd_file(tmp_path / "absent.txt")


def test_load_concatenates_train_then_test_and_drops_difficulty(tmp_path: Path) -> None:
    cfg = _raw_dir(
        tmp_path,
        train=[_line("normal", duration=1), _line("neptune", duration=2)],
        test=[_line("mscan", duration=3)],
    )
    ds = nsl_kdd.load(cfg, seed=0)
    assert list(ds.frame["duration"]) == [1, 2, 3]
    assert "difficulty" not in ds.frame.columns
    assert list(ds.frame.index) == [0, 1, 2]
    assert ds.label_column == "label" and ds.category_column == "attack_category"


def test_load_mapping_label_and_prior(tmp_path: Path) -> None:
    labels = ["normal", "neptune", "satan", "guess_passwd", "rootkit", "snmpguess", "normal"]
    cfg = _raw_dir(
        tmp_path, train=[_line(x) for x in labels[:4]], test=[_line(x) for x in labels[4:]]
    )
    ds = nsl_kdd.load(cfg, seed=0)
    assert list(ds.frame["attack_category"]) == [
        "normal",
        "DoS",
        "Probe",
        "R2L",
        "U2R",
        "R2L",
        "normal",
    ]
    assert list(ds.frame["label"]) == [0, 1, 1, 1, 1, 1, 0]
    assert ds.natural_positive_rate == pytest.approx(5 / 7)


def test_unknown_label_raises(tmp_path: Path) -> None:
    cfg = _raw_dir(tmp_path, train=[_line("normal")], test=[_line("brand_new_attack")])
    with pytest.raises(LoaderError, match="brand_new_attack"):
        nsl_kdd.load(cfg, seed=0)


def test_missing_file_raises(tmp_path: Path) -> None:
    _write(tmp_path / nsl_kdd.TRAIN_FILE, [_line("normal")])
    with pytest.raises(LoaderError, match="missing"):
        nsl_kdd.load(DatasetConfig("nsl_kdd", tmp_path, None), seed=0)


def test_load_ignores_sample_frac_and_stays_s0(tmp_path: Path) -> None:
    train = [_line("normal")] * 10 + [_line("neptune")] * 5
    _raw_dir(tmp_path, train=train, test=[_line("back")] * 5)
    ds = nsl_kdd.load(DatasetConfig("nsl_kdd", tmp_path, 0.4), seed=0)
    assert len(ds.frame) == 20  # S0: sampling is never done inside a loader


def test_load_source_file_and_metadata_columns(tmp_path: Path) -> None:
    cfg = _raw_dir(
        tmp_path,
        train=[_line("normal"), _line("neptune"), _line("satan")],
        test=[_line("mscan"), _line("normal")],
    )
    ds = nsl_kdd.load(cfg, seed=0)
    col = ds.frame["source_file"]
    assert isinstance(col.dtype, pd.CategoricalDtype)
    assert list(col) == ["KDDTrain+"] * 3 + ["KDDTest+"] * 2
    assert list(col.cat.categories) == ["KDDTrain+", "KDDTest+"]
    assert ds.metadata_columns == ("source_file",)
    assert ds.raw_label_column == "attack_type"


def test_feature_columns_exclude_label_category_raw_label_and_metadata(tmp_path: Path) -> None:
    ds = nsl_kdd.load(_raw_dir(tmp_path, train=[_line("normal")], test=[_line("back")]), seed=0)
    feats = ds.feature_columns()
    assert feats == list(nsl_kdd.FEATURE_NAMES)
    for c in ("label", "attack_category", "attack_type", "source_file"):
        assert c not in feats


def test_sampling_per_source_file_differs_from_global(tmp_path: Path) -> None:
    # 5 normal in each file at frac 0.5: per file 3 + 3 = 6; globally round_half_up(5.0) = 5.
    cfg = _raw_dir(tmp_path, train=[_line("normal")] * 5, test=[_line("normal")] * 5)
    frame = nsl_kdd.load(cfg, seed=0).frame
    per_file = stratified_sample(frame, "attack_category", 0.5, 0, within="source_file")
    assert per_file.counts == {("KDDTrain+", "normal"): 3, ("KDDTest+", "normal"): 3}
    assert stratified_sample(frame, "attack_category", 0.5, 0).counts == {"normal": 5}


def test_mapping_covers_the_known_label_set() -> None:
    assert set(nsl_kdd.ATTACK_CATEGORY.values()) == set(nsl_kdd.CATEGORIES)
    assert len(nsl_kdd.ATTACK_CATEGORY) == 40  # normal + 39 attack labels in Train+ u Test+
