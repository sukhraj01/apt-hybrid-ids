"""SHAP units on synthetic data: the gate against a committed log, the log's contents (DEV-36)."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from bench_fixtures import config, make_dataset

from apt_ids.bench import harness, shap_units
from apt_ids.bench.runlog import run_log_payload, write_run_log
from apt_ids.bench.shap_cli import shap_log_id, write_shap_log
from apt_ids.bench.shap_units import SHAP_MODELS, run_shap_unit
from apt_ids.bench.study import StudyConfig
from apt_ids.util.config import DatasetConfig

DS = make_dataset()
CFG = config(SHAP_MODELS, n_folds=3)


def _study() -> StudyConfig:
    return StudyConfig(
        dataset=DatasetConfig(name="synthetic", raw_dir=Path("unused"), sample_frac=1.0),
        pipeline=CFG,
        paper_seeds=(0,),
        honest_seed=0,
        honest_arms=("U",),
    )


@pytest.fixture(scope="module")
def logs(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The 'committed' run logs the gate compares with: the real harness, same models."""
    d = tmp_path_factory.mktemp("logs")
    write_run_log(harness.run_paper_mode(DS, CFG, 0), d)
    write_run_log(harness.run_honest_mode(DS, CFG, 0, "U"), d)
    return d


@pytest.fixture(scope="module")
def paper(logs: Path) -> dict[str, Any]:
    return run_shap_unit(_study(), DS, "paper-s0", logs, sample_size=100)


@pytest.fixture(scope="module")
def honest(logs: Path) -> dict[str, Any]:
    return run_shap_unit(_study(), DS, "honest-U-s0", logs, sample_size=100)


def test_the_gate_passes_against_the_log_of_the_same_run(
    paper: dict[str, Any], honest: dict[str, Any]
) -> None:
    for unit in (paper, honest):
        g = unit["gate"]
        assert g["passed"] and g["n_differences"] == 0 and all(g["structure"].values())
        assert g["n_compared"] == 2 * 14  # ten metrics + four counts, two models
    assert paper["fold"] is None and honest["fold"] == 0
    assert paper["mode"] == "paper" and honest["arm"] == "U"
    assert paper["source_run"]["run_id"].startswith("run_synthetic_paper_paper_seed0_")


def test_the_gate_reports_a_changed_metric_and_a_missing_log(logs: Path, tmp_path: Path) -> None:
    src = next(logs.glob("run_synthetic_paper_*"))
    data = json.loads(src.read_text())
    data["folds"][0]["models"][0]["metrics"]["f1"] += 0.001  # random_forest
    work = tmp_path / "logs"
    work.mkdir()
    (work / src.name).write_text(json.dumps(data))
    bad = run_shap_unit(_study(), DS, "paper-s0", work, sample_size=50)["gate"]
    assert not bad["passed"] and bad["n_differences"] == 1
    assert (
        bad["differences"][0]["model"] == "random_forest" and bad["differences"][0]["name"] == "f1"
    )
    missing = run_shap_unit(_study(), DS, "paper-s0", tmp_path / "nowhere", sample_size=50)["gate"]
    assert not missing["passed"] and "no committed run log" in missing["reason"]


def test_the_gate_reports_a_structural_difference(logs: Path, tmp_path: Path) -> None:
    src = next(logs.glob("run_synthetic_honest_*"))
    data = json.loads(src.read_text())
    data["folds"][0]["features"]["selected"] = ["f0"]
    work = tmp_path / "logs"
    work.mkdir()
    (work / src.name).write_text(json.dumps(data))
    g = run_shap_unit(_study(), DS, "honest-U-s0", work, sample_size=50)["gate"]
    assert not g["passed"] and g["structure"]["selected"] is False


def test_both_models_are_explained_on_the_same_rows_in_their_native_spaces(
    paper: dict[str, Any],
) -> None:
    rf, xg = paper["models"]
    assert (rf["model"], rf["output_space"]) == ("random_forest", "probability")
    assert (xg["model"], xg["output_space"]) == ("xgboost", "log_odds")
    assert "probability" in rf["output_space_label"] and "log-odds" in xg["output_space_label"]
    assert rf["n_explained"] == xg["n_explained"] == paper["sample"]["size"] == 100
    assert paper["sample"]["rule"].startswith("numpy.random.default_rng(seed)")
    assert len(paper["sample"]["indices_sha256"]) == 64
    for m in (rf, xg):
        assert m["additivity"]["within_tolerance"]
        assert m["additivity"]["max_abs_error"] <= m["additivity"]["tolerance"]
        assert list(m["mean_abs_shap"]) == m["ranking"]  # best first
        assert m["top10"] == m["ranking"][:10]
    assert "not additive" in paper["hybrid_note"]


def test_the_sample_depends_only_on_rows_and_seed(logs: Path) -> None:
    a = run_shap_unit(_study(), DS, "paper-s0", logs, sample_size=100)["sample"]
    b = run_shap_unit(_study(), DS, "paper-s0", logs, sample_size=100)["sample"]
    c = run_shap_unit(_study(), DS, "paper-s0", logs, sample_size=60)["sample"]
    assert a == b and a["indices_sha256"] != c["indices_sha256"]
    all_rows = run_shap_unit(_study(), DS, "paper-s0", logs, sample_size=10_000)["sample"]
    assert all_rows["size"] == all_rows["n_test"]  # all rows when fewer than the sample size


def test_port_column_absent_present_and_not_in_the_model_matrix(
    logs: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plain = run_shap_unit(_study(), DS, "paper-s0", logs, sample_size=50)
    for m in plain["models"]:
        assert m["port"] == {
            "column": None, "in_model_matrix": False, "rank": None, "mean_abs_shap": None,
            "mi_rank_of_all_pearson_kept": None,
        }  # fmt: skip
    selected = plain["features"]["selected"]
    monkeypatch.setitem(shap_units.PORT_COLUMNS, "synthetic", selected[0])
    present = run_shap_unit(_study(), DS, "paper-s0", logs, sample_size=50)
    for m in present["models"]:
        p = m["port"]
        assert p["in_model_matrix"] and p["rank"] == m["ranking"].index(selected[0]) + 1
        assert p["mean_abs_shap"] == m["mean_abs_shap"][selected[0]]
        assert p["mi_rank_of_all_pearson_kept"] >= 1
    monkeypatch.setitem(shap_units.PORT_COLUMNS, "synthetic", "not_a_column")
    gone = run_shap_unit(_study(), DS, "paper-s0", logs, sample_size=50)
    assert all(
        not m["port"]["in_model_matrix"] and m["port"]["rank"] is None for m in gone["models"]
    )


def test_spearman_against_mi_is_over_the_model_features(paper: dict[str, Any]) -> None:
    for m in paper["models"]:
        assert m["shap_vs_mi"]["n"] == len(paper["features"]["selected"]) == m["n_features"]
        rho = m["shap_vs_mi"]["spearman"]
        assert rho is None or -1.0 <= rho <= 1.0


def test_the_log_holds_aggregates_only_and_serialises_without_nan(
    paper: dict[str, Any], tmp_path: Path
) -> None:
    for m in paper["models"]:
        for feat, b in m["swarm"].items():
            assert feat in m["ranking"][:15]
            assert len(b["edges"]) == len(b["counts"]) + 1 and sum(b["counts"]) == 100
            assert len(b["mean_pct"]) == len(b["counts"])
    path = write_shap_log({**paper, "environment": {}, "git": {}}, tmp_path)
    assert path.name == shap_log_id(paper) + ".json"
    assert path.name.startswith("shap_synthetic_paper_paper_seed0_")
    assert path.stat().st_size < 200_000
    assert json.loads(path.read_text())["run_id"] == path.stem


def test_only_the_two_frozen_units_exist() -> None:
    study = _study()
    assert shap_units.parse_run(study, "paper-s0") == ("paper", "paper", 0)
    assert shap_units.parse_run(study, "honest-U-s0") == ("honest", "U", 0)
    for bad in ("paper-s1", "honest-B-s0", "nonsense"):
        with pytest.raises(KeyError):
            shap_units.parse_run(study, bad)


def test_the_config_hash_equals_the_harness_run_hash(paper: dict[str, Any], logs: Path) -> None:
    result = harness.run_paper_mode(DS, CFG, 0)
    assert paper["config_hash"] == result.config_hash == run_log_payload(result)["config_hash"]
    again = copy.deepcopy(paper["config"])
    assert again["model_config"]["n_jobs"] == 1
