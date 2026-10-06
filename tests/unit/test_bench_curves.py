"""The curve run and its sanity gate (DEV-34 items 7 and 8), on synthetic data."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from bench_fixtures import config, make_dataset
from m7a_fixtures import MODELS

from apt_ids.bench import harness
from apt_ids.bench.curves import (
    CROSS_PLATFORM_CEILING,
    CURVE_RUNS,
    compare_logs,
    curve_result,
    run_curve_runs,
    summary_row,
)
from apt_ids.bench.runlog import curve_log_payload, run_id, run_log_payload
from apt_ids.bench.study import StudyConfig
from apt_ids.util.config import DatasetConfig

DS = make_dataset()
CFG = config(MODELS, n_folds=3)


def _study() -> StudyConfig:
    return StudyConfig(
        dataset=DatasetConfig(name="synthetic", raw_dir=Path("unused"), sample_frac=1.0),
        pipeline=CFG,
        paper_seeds=(0, 1, 2),
        honest_seed=0,
        honest_arms=("U", "B"),
    )


def test_curves_change_no_metric_no_config_hash_and_no_old_log_key() -> None:
    plain = harness.run_paper_mode(DS, CFG, 0)
    with_curves = harness.run_paper_mode(DS, CFG, 0, curve_points=25)
    assert plain.config_hash == with_curves.config_hash
    p_models = {o.model: o for o in plain.folds[0].models}
    for o in with_curves.folds[0].models:
        assert o.metrics is not None and o.curves is not None
        assert o.metrics.as_dict() == p_models[o.model].metrics.as_dict()  # type: ignore[union-attr]
        assert o.curves.roc_auc == o.metrics.roc_auc and o.curves.pr_auc == o.metrics.pr_auc
        assert o.curves.n_points == 25 and o.curves.roc_tpr is not None
    assert all(o.curves is None for o in plain.folds[0].models)
    payload = run_log_payload(plain)
    assert not any("curves" in m for f in payload["folds"] for m in f["models"])  # M5 layout
    payload2 = run_log_payload(with_curves)
    assert all("curves" in m for f in payload2["folds"] for m in f["models"])


def test_honest_max_folds_runs_fold_zero_identically() -> None:
    full = harness.run_honest_mode(DS, CFG, 0, "U")
    one = harness.run_honest_mode(DS, CFG, 0, "U", curve_points=10, max_folds=1)
    assert len(full.folds) == 3 and len(one.folds) == 1 and one.config_hash == full.config_hash
    f0, g0 = full.folds[0], one.folds[0]
    assert (f0.fold, f0.n_train, f0.n_test) == (g0.fold, g0.n_train, g0.n_test)
    assert f0.features == g0.features
    for a, b in zip(f0.models, g0.models, strict=True):
        assert a.metrics is not None and b.metrics is not None
        assert a.metrics.as_dict() == b.metrics.as_dict()


def test_curve_log_layout_and_run_id() -> None:
    res = curve_result(_study(), DS, "paper-s0", 12)
    payload = curve_log_payload(res, 12, None)
    assert payload["kind"] == "curves" and payload["curve_points"] == 12
    assert payload["run_id"].startswith("curves_synthetic_paper_paper_seed0_")
    assert payload["source_run_id"] == run_id(res)
    assert payload["config_hash"] == res.config_hash
    json.dumps(payload, allow_nan=False)
    with pytest.raises(KeyError):
        curve_result(_study(), DS, "paper-s1", 12)


def test_run_curve_runs_writes_curves_logs_only(tmp_path: Path) -> None:
    paths = run_curve_runs(_study(), DS, tmp_path, tmp_path, curve_points=10)
    assert len(paths) == len(CURVE_RUNS) == 2
    assert all(p.name.startswith("curves_") for p in paths)
    assert not list(tmp_path.glob("run_*"))
    honest = json.loads(paths[1].read_text())
    assert (
        len(honest["folds"]) == 1 and honest["folds"][0]["fold"] == 0 and honest["max_folds"] == 1
    )
    with pytest.raises(KeyError):
        run_curve_runs(_study(), DS, tmp_path, tmp_path, runs=("paper-s7",))


@pytest.fixture(scope="module")
def pair() -> tuple[dict[str, Any], dict[str, Any]]:
    old = run_log_payload(harness.run_honest_mode(DS, CFG, 0, "U"))
    new = curve_log_payload(
        harness.run_honest_mode(DS, CFG, 0, "U", curve_points=10, max_folds=1), 10, 1
    )
    return old, new


def test_gate_passes_exactly_on_identical_runs(pair: tuple[dict[str, Any], dict[str, Any]]) -> None:
    old, new = pair
    cmp = compare_logs(new, old, exact_required=True)
    assert cmp.passed and cmp.max_abs == 0.0 and not cmp.mismatches and cmp.row_diff == 0
    assert len(cmp.diffs) == len(MODELS) * (10 + 4)  # ten metrics and four confusion counts
    row = summary_row("synthetic", cmp)
    assert row["verdict"] == "PASS" and row["n_nonzero"] == 0 and row["rule"] == "exact"


def test_gate_reports_a_single_tiny_difference_when_exact_is_required(
    pair: tuple[dict[str, Any], dict[str, Any]],
) -> None:
    old, new = pair
    bad = copy.deepcopy(new)
    m = bad["folds"][0]["models"][0]["metrics"]
    m["f1"] = m["f1"] - 1e-9
    cmp = compare_logs(bad, old, exact_required=True)
    assert not cmp.passed and len(cmp.mismatches) == 1
    assert cmp.mismatches[0].name == "f1" and cmp.max_abs == pytest.approx(1e-9)
    assert summary_row("synthetic", cmp)["verdict"] == "MISMATCH"
    # the same difference is inside the cross-platform allowance, and a big one is not
    assert compare_logs(bad, old, exact_required=False).passed
    m["f1"] = m["f1"] - 2 * CROSS_PLATFORM_CEILING
    assert not compare_logs(bad, old, exact_required=False).passed


def test_gate_catches_structure_hash_and_status_differences(
    pair: tuple[dict[str, Any], dict[str, Any]],
) -> None:
    old, new = pair
    other_hash = {**new, "config_hash": "0" * 64}
    assert not compare_logs(other_hash, old, exact_required=False).passed
    rows = copy.deepcopy(new)
    rows["folds"][0]["n_test"] += 5
    assert not compare_logs(rows, old, exact_required=False).passed  # above the 4-row allowance
    rows["folds"][0]["n_test"] = new["folds"][0]["n_test"] + 3
    assert compare_logs(rows, old, exact_required=False).row_diff == 3
    assert not compare_logs(rows, old, exact_required=True).passed
    notrun = copy.deepcopy(new)
    notrun["folds"][0]["models"][1]["metrics"] = None
    cmp = compare_logs(notrun, old, exact_required=False)
    assert not cmp.structure["status"] and not cmp.passed
    feats = copy.deepcopy(new)
    feats["folds"][0]["features"]["selected"] = ["x"]
    assert not compare_logs(feats, old, exact_required=True).passed
    assert compare_logs(feats, old, exact_required=False).passed  # selection is exact-only


def test_emit_gate_rows_use_exact_rule_for_linux_pairs_and_allowance_for_mac(
    tmp_path: Path,
) -> None:
    from apt_ids.bench.emit import gate_rows
    from apt_ids.bench.runlog import write_curve_log, write_run_log

    cfg = config(MODELS, dataset="nsl_kdd", n_folds=2)
    old = harness.run_honest_mode(DS, cfg, 0, "U")
    new = harness.run_honest_mode(DS, cfg, 0, "U", curve_points=8, max_folds=1)
    env_linux = {"platform": "Linux-5.15-x86_64"}
    env_mac = {"platform": "macOS-15-arm64"}
    write_run_log(old, tmp_path, env_mac)
    write_curve_log(new, tmp_path, 8, 1, env_linux)
    summary, detail = gate_rows(tmp_path)
    assert len(summary) == 1 and summary[0]["verdict"] == "PASS" and not detail
    assert "cross-platform" in str(summary[0]["rule"]) and "macOS" in str(summary[0]["rule"])
    write_run_log(old, tmp_path, env_linux)
    summary, _ = gate_rows(tmp_path)
    assert str(summary[0]["rule"]).startswith("exact")


def test_gate_tolerates_an_earlier_log_that_predates_the_mi_ranking(
    pair: tuple[dict[str, Any], dict[str, Any]],
) -> None:
    old, new = pair
    legacy = copy.deepcopy(old)
    for f in legacy["folds"]:
        del f["features"]["mi_ranking"]  # as the M5 NSL-KDD / UNSW-NB15 logs
    assert compare_logs(new, legacy, exact_required=True).passed


def test_cross_platform_ceiling_gates_metrics_not_confusion_counts(
    pair: tuple[dict[str, Any], dict[str, Any]],
) -> None:
    old, new = pair
    bad = copy.deepcopy(new)
    bad["folds"][0]["models"][0]["metrics"]["confusion"]["tp"] += 30  # a count, DEV-34 Am. 2
    cmp = compare_logs(bad, old, exact_required=False)
    assert cmp.passed and cmp.max_count_diff == 30.0 and cmp.max_abs == 0.0
    assert not compare_logs(bad, old, exact_required=True).passed
