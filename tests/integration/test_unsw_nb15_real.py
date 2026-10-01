"""Structure-only checks of the real UNSW-NB15 files. Asserts and prints no per-class counts."""

from __future__ import annotations

from pathlib import Path

import pytest

from apt_ids.data import unsw_nb15 as u
from apt_ids.util.config import DatasetConfig

RAW = Path(__file__).resolve().parents[2] / "data" / "raw" / "unsw_nb15"
# Row counts as checked by docs/evidence/unsw_nb15_integrity.py and the official page.
PARTITION_ROWS = {"UNSW_NB15_training-set": 175_341, "UNSW_NB15_testing-set": 82_332}
RAW_ROWS_AFTER_BOUNDARY = 2_540_044
RAW_BOUNDARY_DROPPED = 3


def _need(names: tuple[str, ...]) -> None:
    missing = [n for n in names if not (RAW / n).is_file()]
    if missing:
        pytest.skip(f"UNSW-NB15 files not present under {RAW}: {missing}")


@pytest.mark.data
def test_real_partition_structure() -> None:
    _need(u.PARTITION_FILES)
    ds = u.load(DatasetConfig("unsw_nb15", RAW, None, source="partition"), seed=0)
    f = ds.frame
    assert list(f.columns) == [
        *u.PARTITION_COLUMNS[:-2],
        u.ATTACK_TYPE_COLUMN,
        u.CATEGORY_COLUMN,
        u.LABEL_COLUMN,
        u.SOURCE_FILE_COLUMN,
    ]
    assert f[u.SOURCE_FILE_COLUMN].astype(str).value_counts().to_dict() == PARTITION_ROWS
    assert set(f[u.CATEGORY_COLUMN]) <= set(u.CATEGORIES)
    assert 0.0 < ds.natural_positive_rate < 1.0
    feats = ds.feature_columns()
    assert "source_file" not in feats and "id" not in feats


@pytest.mark.data
def test_real_raw_structure() -> None:
    _need((*u.RAW_FILES, u.FEATURES_FILE))
    rr = u.read_raw(RAW)
    assert rr.boundary_dropped == RAW_BOUNDARY_DROPPED
    assert len(rr.frame) == RAW_ROWS_AFTER_BOUNDARY
    ds = u.load(DatasetConfig("unsw_nb15", RAW, None, source="raw"), seed=0)
    f = ds.frame
    assert len(f) == RAW_ROWS_AFTER_BOUNDARY
    assert list(f.columns) == [
        *u.RAW_COLUMNS[:-2],
        u.ATTACK_TYPE_COLUMN,
        u.CATEGORY_COLUMN,
        u.LABEL_COLUMN,
        u.SOURCE_FILE_COLUMN,
    ]
    assert set(f[u.CATEGORY_COLUMN]) <= set(u.CATEGORIES)
    assert set(f[u.SOURCE_FILE_COLUMN].astype(str)) == {p.removesuffix(".csv") for p in u.RAW_FILES}
    assert "source_file" not in ds.feature_columns()
    assert 0.0 < ds.natural_positive_rate < 1.0
