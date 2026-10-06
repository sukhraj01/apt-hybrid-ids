"""bench.ablation (M6b, DEV-33) on the synthetic NSL-KDD-shaped dataset: arms, views, leakage."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest
from bench_fixtures import config, make_dataset, make_spec

from apt_ids.balance.smote_tomek import smote_tomek, smote_tomek_marked
from apt_ids.bench import ablation, harness
from apt_ids.bench.ablation import (
    UnitResult,
    parse_analysis_spec,
    plan_folds,
    run_unit,
    unit_log_payload,
    write_unit_log,
)
from apt_ids.bench.harness import prepare_s2
from apt_ids.split.splitters import honest_mode_folds
from apt_ids.util.config import ConfigError

SEED = 2


def _arm(result: UnitResult, fold: int, arm: str) -> ablation.ArmFold:
    return next(a for a in result.folds[fold].arms if a.arm == arm)


# ------------------------------------------------------------------------------------- plan
def test_plan_real_rows_keep_the_honest_folds_and_synthetic_rows_are_dealt() -> None:
    prep = prepare_s2(make_dataset(), config(), SEED)
    y = prep.y.to_numpy()
    marked = smote_tomek_marked(prep.x, prep.y, SEED)
    plans = plan_folds(y, SEED, 5, marked)
    honest = list(honest_mode_folds(y, SEED, 5))
    assert len(plans) == 5
    seen = np.zeros(len(marked.y), dtype=int)
    for plan, sp in zip(plans, honest, strict=True):
        # the real test rows are the honest fold's test rows, whatever the arm
        assert np.array_equal(plan.test_idx, sp.test_idx)
        assert np.array_equal(plan.train_idx, sp.train_idx)
        assert plan.leak_train is not None and plan.leak_test is not None
        src = marked.source_index[plan.leak_test]
        real_in_test = set(src[src >= 0].tolist())
        removed = set(sp.test_idx.tolist()) - real_in_test
        assert real_in_test <= set(sp.test_idx.tolist())  # V_real is a subset of the H0 test rows
        assert len(removed) == len(sp.test_idx) - len(real_in_test)
        # a removed row is exactly one that Tomek dropped (absent from the resampled frame)
        assert removed.isdisjoint(marked.source_index.tolist())
        # train and test positions partition the resampled frame
        assert set(plan.leak_train).isdisjoint(plan.leak_test)
        assert plan.leak_train.size + plan.leak_test.size == len(marked.y)
        seen[plan.leak_test] += 1
    assert np.all(seen == 1)  # every resampled row is in exactly one test fold
    # synthetic rows: equal shares per fold (at most one apart)
    shares = [int(marked.is_synthetic[p.leak_test].sum()) for p in plans if p.leak_test is not None]
    assert max(shares) - min(shares) <= 1 and sum(shares) == marked.n_synthetic


def test_plan_p_rows_are_a_balanced_subset_of_each_test_fold() -> None:
    prep = prepare_s2(make_dataset(), config(), SEED)
    y = prep.y.to_numpy()
    for plan in plan_folds(y, SEED, 5, None):
        assert plan.leak_train is None and plan.leak_test is None
        yp = y[plan.p_idx]
        assert (yp == 1).sum() == (yp == 0).sum()
        assert set(plan.p_idx.tolist()) <= set(plan.test_idx.tolist())


# --------------------------------------------------------------------------------- run_unit
def test_main_unit_has_three_arms_and_the_views_of_the_design() -> None:
    ds, cfg, spec = make_dataset(), config(), make_spec()
    result = run_unit(ds, cfg, spec, "synthetic", "main", SEED)
    assert [a.arm for a in result.folds[0].arms] == ["H0", "H1", "L"]
    assert set(_arm(result, 0, "H0").view_counts) == {"natural", "P"}
    assert set(_arm(result, 0, "L").view_counts) == {"all", "real", "real_P"}
    prep = prepare_s2(ds, cfg, SEED)
    sp = list(honest_mode_folds(prep.y.to_numpy(), SEED, cfg.n_folds))
    for fold, split in zip(result.folds, sp, strict=True):
        h0, h1, leak = (_arm(result, fold.fold, a) for a in ("H0", "H1", "L"))
        # H0 and H1 are scored on the very same real test rows (paired folds)
        assert h0.view_counts == h1.view_counts
        assert h0.view_counts["natural"]["n"] == split.n_test == fold.n_real_test
        assert fold.leak is not None
        n_real = fold.leak["n_test_real"]
        assert leak.view_counts["real"]["n"] == n_real
        assert n_real + fold.leak["tomek_removed_real_test"] == split.n_test
        assert leak.view_counts["all"]["n"] == n_real + fold.leak["n_test_synthetic"]
        assert h0.n_train == split.n_train  # H0 trains on exactly the real train rows
        assert h1.n_train > h0.n_train  # SMOTETomek of the train fold grows the minority class


def test_p_view_prevalence_is_half_and_identical_across_models_and_arms() -> None:
    result = run_unit(make_dataset(), config(), make_spec(), "synthetic", "main", SEED)
    for fold in result.folds:
        counts = [_arm(result, fold.fold, a).view_counts["P"] for a in ("H0", "H1")]
        assert counts[0] == counts[1] and counts[0]["n"] == 2 * counts[0]["n_pos"]
        assert fold.p_counts["1"] == fold.p_counts["0"] == counts[0]["n_pos"]
        for arm in ("H0", "H1"):
            for m in _arm(result, fold.fold, arm).models:
                assert m.views is not None
                c = m.views["P"].confusion
                # every model scored the same rows: same positives, same size
                assert (c.tp + c.fn, c.n) == (counts[0]["n_pos"], counts[0]["n"])


def test_counts_only_plans_without_a_model_or_metric() -> None:
    result = run_unit(
        make_dataset(), config(), make_spec(), "synthetic", "main", SEED, counts_only=True
    )
    assert result.resample is not None and result.resample["n_final"] > 0
    assert all(f.arms == () for f in result.folds)
    assert all(f.leak is not None for f in result.folds)


def test_resample_record_equals_a_plain_smote_tomek_of_the_full_frame() -> None:
    ds, cfg = make_dataset(), config()
    result = run_unit(ds, cfg, make_spec(), "synthetic", "main", SEED, counts_only=True)
    prep = prepare_s2(ds, cfg, SEED)
    _, y_bal, rep = smote_tomek(prep.x, prep.y, SEED)  # paper_mode's S3 for the same seed
    r = result.resample
    assert r is not None
    assert r["n_final"] == len(y_bal) == rep.n_total_after
    assert r["synthetic_created"] == rep.synthetic and r["tomek_links"] == rep.tomek_links_removed
    assert r["real_kept"] + r["synthetic_kept"] == r["n_final"]


def test_h0_and_h1_reproduce_the_m5_honest_arms() -> None:
    """The same S2 frame, folds and seeds: arms U / B of the harness give the same metrics."""
    ds, cfg = make_dataset(), config()
    result = run_unit(ds, cfg, make_spec(), "synthetic", "main", SEED)
    for arm, m5_arm in (("H0", "U"), ("H1", "B")):
        m5 = harness.run_honest_mode(ds, cfg, SEED, m5_arm)  # type: ignore[arg-type]
        for fold, ref in zip(result.folds, m5.folds, strict=True):
            for m, o in zip(_arm(result, fold.fold, arm).models, ref.models, strict=True):
                assert m.model == o.model and m.views is not None and o.metrics is not None
                got = m.views["natural"]
                assert got.confusion == o.metrics.confusion
                assert got.roc_auc == pytest.approx(o.metrics.roc_auc)
                assert got.pr_auc == pytest.approx(o.metrics.pr_auc)


# ---------------------------------------------------------------------- leakage spy tests
class _Spy:
    """Records every frame the fitted steps are fitted on, with the arm they belong to."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.fits: list[tuple[str, pd.DataFrame]] = []
        self.smote_in: list[pd.DataFrame] = []
        rec = self

        class SpyPearson(harness.PearsonFilter):
            def fit(self, x: pd.DataFrame, y: pd.Series | None = None) -> Any:
                rec.fits.append(("pearson", x.copy()))
                return super().fit(x, y)

        class SpyMI(harness.MutualInfoSelector):
            def fit(self, x: pd.DataFrame, y: pd.Series | None = None) -> Any:
                rec.fits.append(("mi", x.copy()))
                return super().fit(x, y)

        class SpyScaler(harness.Standardizer):
            def fit(self, x: pd.DataFrame, y: pd.Series | None = None) -> Any:
                rec.fits.append(("scaler", x.copy()))
                return super().fit(x, y)

        real_marked = ablation.smote_tomek_marked
        real_plain = ablation.smote_tomek

        def spy_marked(x: pd.DataFrame, y: pd.Series, seed: int) -> Any:
            rec.smote_in.append(x.copy())
            return real_marked(x, y, seed)

        def spy_plain(x: pd.DataFrame, y: pd.Series, seed: int) -> Any:
            rec.smote_in.append(x.copy())
            return real_plain(x, y, seed)

        monkeypatch.setattr(harness, "PearsonFilter", SpyPearson)
        monkeypatch.setattr(harness, "MutualInfoSelector", SpyMI)
        monkeypatch.setattr(harness, "Standardizer", SpyScaler)
        monkeypatch.setattr(ablation, "smote_tomek_marked", spy_marked)
        monkeypatch.setattr(ablation, "smote_tomek", spy_plain)


def _rows(frame: pd.DataFrame) -> set[tuple[float, ...]]:
    return {tuple(r) for r in frame.to_numpy().tolist()}


def test_every_fitted_step_sees_only_the_train_rows_of_its_arm(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ds, cfg = make_dataset(), config(models=("naive_bayes",))
    spec = make_spec(("naive_bayes",))
    spy = _Spy(monkeypatch)
    result = run_unit(ds, cfg, spec, "synthetic", "main", SEED)
    prep = prepare_s2(ds, cfg, SEED)
    marked = smote_tomek_marked(prep.x, prep.y, SEED)
    plans = plan_folds(prep.y.to_numpy(), SEED, cfg.n_folds, marked)
    # arm order per fold: H0, H1, L; every arm fits pearson, mi, scaler once
    assert len(spy.fits) == 5 * 3 * 3
    assert len(spy.smote_in) == 1 + 5  # the full frame once, then each real train fold (arm H1)
    pd.testing.assert_frame_equal(spy.smote_in[0], prep.x)  # L*: the FULL frame, before the folds
    for i, plan in enumerate(plans):
        h0, h1, leak = (spy.fits[(i * 3 + j) * 3 : (i * 3 + j) * 3 + 3] for j in range(3))
        test_rows = _rows(prep.x.iloc[plan.test_idx])
        for step, frame in h0:
            assert list(frame.index) == list(plan.train_idx) or step != "pearson"
            assert set(frame.index).isdisjoint(plan.test_idx)
        # H1: SMOTETomek ran on the real train fold only (its input), and no step sees a test row
        pd.testing.assert_frame_equal(spy.smote_in[1 + i], prep.x.iloc[plan.train_idx])
        assert _rows(h1[0][1]).isdisjoint(test_rows)
        # L*: the fit frame is the resampled rows outside the fold; no real test row is in it
        assert plan.leak_train is not None and plan.leak_test is not None
        assert len(leak[0][1]) == plan.leak_train.size
        assert _rows(leak[0][1]).isdisjoint(test_rows)
        pd.testing.assert_frame_equal(
            leak[0][1].reset_index(drop=True),
            marked.x.iloc[plan.leak_train].reset_index(drop=True),
        )
    assert result.folds[0].arms[0].features is not None


# ------------------------------------------------------------------------------ ablation
def test_ablation_removes_the_port_before_resampling_and_selection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ds, cfg = make_dataset(), config(models=("naive_bayes",))
    spec = make_spec(("naive_bayes",))
    spy = _Spy(monkeypatch)
    result = run_unit(ds, cfg, spec, "synthetic", "ablation", SEED)
    assert "f3" not in result.s2_columns
    assert "f3" not in spy.smote_in[0].columns  # removed before SMOTETomek ...
    assert all("f3" not in frame.columns for _, frame in spy.fits)  # ... and before any step
    assert [a.arm for a in result.folds[0].arms] == ["H0", "L", "H0_port_only"]
    single = _arm(result, 0, "H0_port_only")
    assert single.features is None  # no Pearson / MI / scaler for the single-feature check
    assert [m.model for m in single.models] == ["naive_bayes"]  # only listed models that run
    assert result.config["port_column"] == "f3"
    assert result.config["variant"] == "ablation"


def test_single_feature_models_see_the_port_column_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []
    real_create = ablation.create

    def spy_create(name: str, model_cfg: Any, seed: int) -> Any:
        clf = real_create(name, model_cfg, seed)
        real_fit = clf.fit

        def fit(x: Any, y: Any) -> Any:
            seen.append(list(x.columns))
            return real_fit(x, y)

        clf.fit = fit  # type: ignore[method-assign]
        return clf

    monkeypatch.setattr(ablation, "create", spy_create)
    ds, cfg = make_dataset(), config(models=("decision_tree",))
    spec = make_spec(("decision_tree",))
    run_unit(ds, cfg, spec, "synthetic", "ablation", SEED)
    assert ["f3"] in seen  # the port-only fits
    assert all(cols == ["f3"] or "f3" not in cols for cols in seen)


def test_no_port_column_means_no_ablation() -> None:
    spec = make_spec(port=None)
    with pytest.raises(ConfigError, match="no port column"):
        run_unit(make_dataset(), config(), spec, "synthetic", "ablation", SEED, counts_only=True)
    spec = make_spec(port="missing_col")
    with pytest.raises(ConfigError, match="not in the S2 feature matrix"):
        run_unit(make_dataset(), config(), spec, "synthetic", "ablation", SEED, counts_only=True)


# ------------------------------------------------------------------------ NOT RUN, logs, config
def test_a_failing_model_is_recorded_not_run_and_the_rest_continue(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_create = ablation.create

    def flaky(name: str, model_cfg: Any, seed: int) -> Any:
        if name == "naive_bayes":
            raise RuntimeError("boom")
        return real_create(name, model_cfg, seed)

    monkeypatch.setattr(ablation, "create", flaky)
    result = run_unit(make_dataset(), config(), make_spec(), "synthetic", "main", SEED)
    for arm in result.folds[0].arms:
        by = {m.model: m for m in arm.models}
        assert by["naive_bayes"].views is None and by["naive_bayes"].error == "RuntimeError: boom"
        assert by["decision_tree"].views is not None
    payload = unit_log_payload(result, {"python": "x"}, {"commit": "c", "dirty": False})
    assert "H0/naive_bayes/fold0" in payload["not_run"]
    assert any(m["status"] == "NOT RUN" for m in payload["folds"][0]["arms"][0]["models"])


def test_log_round_trip_is_strict_json_with_the_reported_metrics(tmp_path: Path) -> None:
    result = run_unit(make_dataset(), config(), make_spec(), "synthetic", "main", SEED)
    path = write_unit_log(result, tmp_path, {"python": "x"}, {"commit": "c", "dirty": False})
    log = json.loads(path.read_text("utf-8"))
    assert path.stem == log["run_id"] and log["run_id"].startswith("m6b_synthetic_main_seed2_")
    metrics = log["folds"][0]["arms"][0]["models"][0]["views"]["natural"]
    assert set(metrics) >= set(ablation.REPORTED_METRICS) | {"confusion", "notes"}
    assert "paper_auc" not in metrics  # DEV-33 item 4: balanced_accuracy under its own name
    c = metrics["confusion"]
    rec, spec_ = c["tp"] / (c["tp"] + c["fn"]), c["tn"] / (c["tn"] + c["fp"])
    assert metrics["balanced_accuracy"] == pytest.approx((rec + spec_) / 2)
    assert log["resample"]["n_final"] > 0 and log["config"]["design"] == ablation.DESIGN


def test_config_hash_follows_the_variant_and_seed() -> None:
    ds, cfg, spec = make_dataset(), config(), make_spec()
    a = run_unit(ds, cfg, spec, "synthetic", "main", 0, counts_only=True)
    b = run_unit(ds, cfg, spec, "synthetic", "ablation", 0, counts_only=True)
    c = run_unit(ds, cfg, spec, "synthetic", "main", 1, counts_only=True)
    assert len({a.config_hash, b.config_hash, c.config_hash}) == 3


def _yaml(**over: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "design": "m6b-1",
        "datasets": {"d": {"study": "s.yaml", "port_column": None}},
        "fold_seeds": [0, 1],
        "models": ["decision_tree", "mlp"],
        "seed_restricted": {"mlp": [0]},
        "single_feature_models": ["decision_tree"],
    }
    data.update(over)
    return data


def test_spec_parsing_and_seed_restriction() -> None:
    spec = parse_analysis_spec(_yaml(), Path("/base"))
    assert spec.datasets["d"].study == Path("/base/s.yaml")
    assert spec.models_for(0) == ("decision_tree", "mlp")
    assert spec.models_for(1) == ("decision_tree",)  # mlp runs at fold seed 0 only
    assert spec.single_feature_models_for(1) == ("decision_tree",)


@pytest.mark.parametrize(
    "bad, match",
    [
        ({"design": "m6b-2"}, "design"),
        ({"extra": 1}, "unknown keys"),
        ({"models": ["nope"]}, "not registered"),
        ({"models": []}, "non-empty"),
        ({"seed_restricted": {"knn": [0]}}, "not analysis models"),
        ({"single_feature_models": ["knn"]}, "not analysis models"),
        ({"fold_seeds": [0, 0]}, "distinct"),
        ({"datasets": {"d": {"study": "s.yaml"}}}, "exactly the keys"),
    ],
)
def test_spec_rejects_bad_configs(bad: dict[str, Any], match: str) -> None:
    with pytest.raises(ConfigError, match=match):
        parse_analysis_spec(_yaml(**bad), Path("."))


def test_the_committed_analysis_config_parses_and_names_the_frozen_studies() -> None:
    root = Path(__file__).resolve().parents[2]
    spec = ablation.load_analysis_spec(root / "configs" / "m6b_analysis.yaml")
    assert list(spec.datasets) == ["nsl_kdd", "unsw_nb15", "cic_ids2017", "cse_cic_ids2018"]
    assert all(d.study.exists() for d in spec.datasets.values())
    assert {n: d.port_column for n, d in spec.datasets.items()} == {
        "nsl_kdd": None,
        "unsw_nb15": None,
        "cic_ids2017": "Destination Port",
        "cse_cic_ids2018": "Dst Port",
    }
    assert spec.models_for(1) == tuple(m for m in spec.models if m != "mlp")
    for name in ("svm", "kernel_svm", "cnn", "ann", "gradient_boosting", "adaboost"):
        assert name not in spec.models
