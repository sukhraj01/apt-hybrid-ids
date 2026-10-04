"""Structure-only check of the real CIC-IDS2017 S2 frame through the M5c study config (DEV-31).

Asserts no per-class count and no metric: only that the model matrix is finite, still holds
``Destination Port`` (DEV-08) and both ``Fwd Header Length`` columns before selection (Q10), and
that S0 has no ``Protocol`` column, so the paper's Fig. 8 one-hot has nothing to encode (DEV-31).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from apt_ids.bench.harness import forbidden_columns, prepare_s2
from apt_ids.bench.loaders import load_study_dataset
from apt_ids.bench.study import load_study_config
from apt_ids.data import cic_ids2017 as c

REPO = Path(__file__).resolve().parents[2]


@pytest.mark.data
def test_real_s2_is_finite_and_keeps_destination_port() -> None:
    raw = REPO / "data" / "raw" / "cic_ids2017"
    missing = [n for n in c.FILES if not (raw / c.RAW_SUBDIR / n).is_file()]
    if missing:
        pytest.skip(f"CIC-IDS2017 files not present under {raw}: {missing}")
    study = load_study_config(REPO / "configs" / "cic_ids2017_m5.yaml")
    ds = load_study_dataset(study, raw)
    prep = prepare_s2(ds, study.pipeline, seed=0)
    assert np.isfinite(prep.x.to_numpy()).all()  # no NaN / inf row survives S2
    cols = set(prep.x.columns)
    assert "Destination Port" in cols  # still a feature before selection
    assert {"Fwd Header Length", "Fwd Header Length.1"} <= cols  # Q10: both in S2
    assert not any(k.startswith("Protocol") for k in ds.frame.columns)  # DEV-31 item 3
    assert len(cols) == c.N_FEATURES and cols == set(ds.feature_columns())  # one-hot is a no-op
    assert not set(forbidden_columns(ds)) & cols
    assert prep.stages[-1].stage == "S2" and len(prep.x) == prep.stages[-1].n
    assert len(prep.x) < prep.stages[-2].n  # the NaN/inf rows and duplicates were dropped
