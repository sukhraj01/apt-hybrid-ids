"""M5c: the CIC-IDS2017 study spec, its S2 frame and the MI ranking in the run log (DEV-31)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from bench_fixtures import FAST

from apt_ids.bench import harness
from apt_ids.bench.harness import PipelineConfig, prepare_s2, run_config_dict
from apt_ids.bench.loaders import LOADERS, load_study_dataset
from apt_ids.bench.runlog import run_log_payload
from apt_ids.bench.study import load_study_config
from apt_ids.data.contract import LoadedDataset
from apt_ids.models.registry import PAPER_MODEL_NAMES, ModelConfig
from apt_ids.util.serialization import config_hash

REPO = Path(__file__).resolve().parents[2]
CONFIG = REPO / "configs" / "cic_ids2017_m5.yaml"
LOGS = REPO / "results" / "logs"
NSL_LOGS = sorted(LOGS.glob("run_nsl_kdd_*.json"))
UNSW_LOGS = sorted(LOGS.glob("run_unsw_nb15_*.json"))


# ------------------------------------------------------------------ the frozen CIC-IDS2017 spec
def test_the_frozen_cic_ids2017_study_config_loads() -> None:
    study = load_study_config(CONFIG)
    p = study.pipeline
    assert study.dataset.name == "cic_ids2017" and "cic_ids2017" in LOADERS
    assert study.dataset.sample_frac == 0.02 and p.sample_frac == 0.02
    assert p.within_column == "source_file" and p.rounding == "half_up"
    assert p.keep_source_files is None and p.keep_categories is None
    assert p.corr_threshold == 0.90 and p.mi_k == 30
    assert p.test_size == 0.3 and p.n_folds == 5 and p.n_jobs == 1
    assert study.paper_seeds == (0, 1, 2) and study.honest_seed == 0
    assert study.honest_arms == ("U", "B")
    assert set(p.model_names) == {*PAPER_MODEL_NAMES, "hybrid_proba_avg"}
    assert len(p.model_names) == 15
    assert study.run_ids() == ("paper-s0", "paper-s1", "paper-s2", "honest-U-s0", "honest-B-s0")


def test_the_cic_ids2017_study_dataset_resolves_to_the_cic_loader(tmp_path: Path) -> None:
    study = load_study_config(CONFIG)
    from apt_ids.data import cic_ids2017

    assert LOADERS["cic_ids2017"] is cic_ids2017.load
    with pytest.raises(Exception, match="missing CIC-IDS2017 file"):
        load_study_dataset(study, tmp_path)


# ------------------------------------------- NSL-KDD and UNSW still resolve to their frozen specs
def _rebuild(config_file: str, log: dict[str, object]) -> dict[str, object]:
    study = load_study_config(REPO / "configs" / config_file)
    config = log["config"]
    assert isinstance(config, dict)
    model_cfg = ModelConfig(
        n_jobs=study.pipeline.n_jobs,
        forbidden_columns=tuple(config["model_config"]["forbidden_columns"]),
    )
    mode, arm, seed = log["mode"], log["arm"], log["seed"]
    assert isinstance(mode, str) and isinstance(arm, str) and isinstance(seed, int)
    return run_config_dict(study.pipeline, mode, arm, seed, model_cfg)  # type: ignore[arg-type]


def test_the_ten_committed_nsl_kdd_and_unsw_logs_are_present() -> None:
    assert len(NSL_LOGS) == 5 and len(UNSW_LOGS) == 5


@pytest.mark.parametrize("log_path", NSL_LOGS, ids=lambda p: p.stem[:40])
def test_nsl_kdd_config_hash_is_unchanged_by_the_cic_ids2017_keys(log_path: Path) -> None:
    log = json.loads(log_path.read_text("utf-8"))
    rebuilt = _rebuild("nsl_kdd_m5.yaml", log)
    assert json.loads(json.dumps(rebuilt)) == log["config"]
    assert config_hash(rebuilt) == log["config_hash"]


@pytest.mark.parametrize("log_path", UNSW_LOGS, ids=lambda p: p.stem[:40])
def test_unsw_config_hash_is_unchanged_by_the_cic_ids2017_keys(log_path: Path) -> None:
    log = json.loads(log_path.read_text("utf-8"))
    rebuilt = _rebuild("unsw_nb15_m5.yaml", log)
    assert json.loads(json.dumps(rebuilt)) == log["config"]
    assert config_hash(rebuilt) == log["config_hash"]


# ------------------------------------------------------ a CIC-IDS2017-shaped S2 (synthetic data)
def _cic_like(n: int = 1_600, seed: int = 0) -> LoadedDataset:
    """CIC-IDS2017 columns that matter here: a repeated Fwd Header Length, a Destination Port
    that separates the classes, NaN/inf in the two rate columns. No Protocol column: the real
    78-feature S0 has none (DEV-31 item 3)."""
    rng = np.random.default_rng(seed)
    label = (rng.random(n) < 0.25).astype("int64")
    hdr = rng.integers(20, 400, n).astype("float64")
    frame = pd.DataFrame(
        {
            "Destination Port": np.where(label == 1, 80.0, rng.integers(1, 65535, n)),
            "Flow Duration": rng.normal(size=n) + label,
            "Flow Bytes/s": rng.normal(size=n),
            "Flow Packets/s": rng.normal(size=n),
            "Fwd Header Length": hdr,
            "Bwd Header Length": rng.integers(20, 400, n).astype("float64"),
            "Fwd Header Length.1": hdr.copy(),
        }
    )
    frame.loc[3, "Flow Bytes/s"] = np.nan
    frame.loc[5, "Flow Bytes/s"] = np.inf
    frame.loc[7, "Flow Packets/s"] = -np.inf
    frame["attack_type"] = np.where(label == 1, "DoS Hulk", "BENIGN")
    frame["attack_category"] = np.where(label == 1, "DoS Hulk", "Benign")
    frame["label"] = label
    frame["source_file"] = np.where(np.arange(n) % 2 == 0, "Monday", "Tuesday")
    return LoadedDataset(
        frame=frame,
        label_column="label",
        category_column="attack_category",
        natural_positive_rate=float(label.mean()),
        raw_label_column="attack_type",
        metadata_columns=("source_file",),
    )


def _cic_cfg(**kw: object) -> PipelineConfig:
    study = load_study_config(CONFIG)
    return dataclasses.replace(
        study.pipeline,
        sample_frac=0.5,
        mi_k=5,
        model_names=FAST,
        **kw,  # type: ignore[arg-type]
    )


def test_s2_has_no_nan_or_inf_row_and_destination_port_is_in_the_model_matrix() -> None:
    ds = _cic_like()
    assert (~np.isfinite(ds.frame[ds.feature_columns()].to_numpy())).any()  # S0 does have them
    prep = prepare_s2(ds, _cic_cfg(), seed=0)
    assert np.isfinite(prep.x.to_numpy()).all()  # S2: no NaN, no +-inf anywhere
    assert "Destination Port" in prep.x.columns  # still a feature before selection (DEV-08)
    assert len(prep.x) == len(prep.y) == prep.stages[-1].n
    assert prep.stages[-1].n < prep.stages[-2].n  # the filters dropped the non-finite rows


def test_with_no_non_numeric_feature_the_one_hot_step_leaves_the_features_unchanged() -> None:
    ds = _cic_like()
    prep = prepare_s2(ds, _cic_cfg(), seed=0)
    assert list(prep.x.columns) == ds.feature_columns()  # same columns, same order
    assert not any(c.startswith("Protocol") for c in prep.x.columns)


def test_forbidden_columns_cover_metadata_label_raw_label_and_category() -> None:
    ds = _cic_like()
    assert set(harness.forbidden_columns(ds)) == {
        "source_file",
        "label",
        "attack_type",
        "attack_category",
    }
    prep = prepare_s2(ds, _cic_cfg(), seed=0)
    assert not set(harness.forbidden_columns(ds)) & set(prep.x.columns)


def test_paper_mode_keeps_one_fwd_header_length_and_logs_the_mi_ranking() -> None:
    result = harness.run_paper_mode(_cic_like(), _cic_cfg(), seed=0)
    feats = result.folds[0].features
    assert feats.pearson_dropped == ("Fwd Header Length.1",)  # the later copy goes, one survives
    ranking = feats.mi_ranking
    names = [n for n, _ in ranking]
    assert "Fwd Header Length.1" not in names and "Fwd Header Length" in names
    scores = [s for _, s in ranking]
    assert scores == sorted(scores, reverse=True) and all(np.isfinite(scores))
    assert names[0] == "Destination Port"  # the planted shortcut ranks first on this toy data
    assert set(feats.selected) == set(names[:5])  # mi_k = 5 here
    payload = run_log_payload(result)
    logged = payload["folds"][0]["features"]["mi_ranking"]
    assert [n for n, _ in logged] == names
    json.dumps(payload, allow_nan=False)  # the log stays strict JSON


def test_honest_mode_runs_on_the_cic_shaped_frame_with_destination_port_in() -> None:
    result = harness.run_honest_mode(_cic_like(), _cic_cfg(n_folds=3), seed=0, arm="U")
    assert len(result.folds) == 3 and not result.not_run()
    assert all("Destination Port" in dict(f.features.mi_ranking) for f in result.folds)
