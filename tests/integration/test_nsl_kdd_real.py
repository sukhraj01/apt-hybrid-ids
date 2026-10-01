"""Structure-only check of the real NSL-KDD files. Asserts no per-class counts."""

from __future__ import annotations

from pathlib import Path

import pytest

from apt_ids.data import nsl_kdd
from apt_ids.util.config import DatasetConfig

RAW = Path(__file__).resolve().parents[2] / "data" / "raw" / "nsl_kdd"
# Line totals of KDDTrain+ and KDDTest+ as checked by docs/evidence/nsl_kdd_integrity.py.
EXPECTED_ROWS = 125_973 + 22_544


@pytest.mark.data
def test_real_nsl_kdd_structure() -> None:
    if not (RAW / nsl_kdd.TRAIN_FILE).is_file() or not (RAW / nsl_kdd.TEST_FILE).is_file():
        pytest.skip(f"NSL-KDD files not present under {RAW}")
    ds = nsl_kdd.load(DatasetConfig("nsl_kdd", RAW, None), seed=0)
    assert len(ds.frame) == EXPECTED_ROWS
    assert list(ds.frame.columns) == [
        *nsl_kdd.FEATURE_NAMES,
        nsl_kdd.ATTACK_TYPE_COLUMN,
        nsl_kdd.CATEGORY_COLUMN,
        nsl_kdd.LABEL_COLUMN,
    ]
    assert set(ds.frame[nsl_kdd.CATEGORY_COLUMN]) == set(nsl_kdd.CATEGORIES)
    assert 0.0 < ds.natural_positive_rate < 1.0
