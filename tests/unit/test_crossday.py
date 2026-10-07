"""The M9 unit runner on synthetic data: leakage spies, determinism, arms, NOT RUN (DEV-38)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any, Self

import numpy as np
import pandas as pd
import pytest

from apt_ids.bench import crossday as cd
from apt_ids.eval.thresholds import select_threshold
from apt_ids.models.base import FeatureInput, FloatMatrix, IntVector, LabelInput
from apt_ids.split.cross_day import DAY_SPLITS
from apt_ids.util.config import ConfigError

ROOT = Path(__file__).resolve().parents[2]
PORT = "Destination Port"
# family -> days it occurs on
FAMILIES = {
    "Benign": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
    "FTP": ["Tuesday"],
    "DoS": ["Wednesday"],
    "Web": ["Thursday"],
    "Bot": ["Friday"],
}


def make_frame(n_per_cell: int = 60, seed: int = 0) -> cd.CrossDayFrame:
    """Five features: f0 / f1 carry the label everywhere, ``leak`` only on Thursday / Friday."""
    rng = np.random.default_rng(seed)
    rows: list[dict[str, Any]] = []
    for fam, days in FAMILIES.items():
        for day in days:
            for _ in range(n_per_cell):
                attack = int(fam != "Benign")
                late = day in ("Thursday", "Friday")
                rows.append(
                    {
                        "f0": rng.normal(2.0 * attack, 1.0),
                        "f1": rng.normal(1.5 * attack, 1.0),
                        "f2": rng.normal(0.0, 1.0),
                        "leak": float(attack) + rng.normal(0, 0.01) if late else rng.normal(),
                        PORT: float(rng.integers(0, 1000)) + 5000.0 * attack,
                        "_y": attack,
                        "_fam": fam,
                        "_day": day,
                    }
                )
    df = pd.DataFrame(rows).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    x = df[["f0", "f1", "f2", "leak", PORT]]
    return cd.CrossDayFrame(
        x=x,
        y=df["_y"].to_numpy(dtype=np.int64),
        family=df["_fam"].to_numpy(dtype=str),
        day=df["_day"].to_numpy(dtype=str),
        cleaning={"rows_loaded": len(df), "rows_cleaned": len(df)},
    )


def make_spec(**overrides: Any) -> cd.CrossDaySpec:
    spec = cd.load_crossday_spec(ROOT / "configs" / "m9_crossday.yaml", ROOT)
    return replace(spec, mi_k=2, mi_sample_size=150, references=("decision_tree",), **overrides)


class SpyModel:
    """A deterministic score from feature 0 of the matrix it is handed; records every call."""

    instances: list[SpyModel] = []

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self.fit_x: pd.DataFrame | None = None
        self.fit_y: np.ndarray[Any, Any] | None = None
        self.calls: list[pd.DataFrame] = []
        SpyModel.instances.append(self)

    def fit(self, x: FeatureInput, y: LabelInput) -> Self:
        assert isinstance(x, pd.DataFrame)
        self.fit_x, self.fit_y = x.copy(), np.asarray(y)
        return self

    def _score(self, x: FeatureInput) -> np.ndarray[Any, Any]:
        assert isinstance(x, pd.DataFrame)
        self.calls.append(x.copy())
        first = x.iloc[:, 0].to_numpy(dtype=float)
        return np.asarray(1.0 / (1.0 + np.exp(-first)))

    def predict_proba(self, x: FeatureInput) -> FloatMatrix:
        p = self._score(x)
        return np.column_stack([1.0 - p, p])

    def predict(self, x: FeatureInput) -> IntVector:
        return (self._score(x) >= 0.5).astype(np.int64)


def spy_build(kind: str, seed: int, n_jobs: int, n_neg: int, n_pos: int) -> SpyModel:
    return SpyModel(kind)


@pytest.fixture(autouse=True)
def _reset_spies() -> None:
    SpyModel.instances = []


def test_spec_loads_the_frozen_config_and_rejects_changes(tmp_path: Path) -> None:
    spec = cd.load_crossday_spec(ROOT / "configs" / "m9_crossday.yaml", ROOT)
    assert spec.design == cd.DESIGN and spec.seeds == (0, 1, 2) and spec.splits == cd.SPLITS
    assert spec.mi_sample_size == 200_000 and spec.port_column == "Destination Port"
    text = (ROOT / "configs" / "m9_crossday.yaml").read_text("utf-8")
    bad = tmp_path / "bad.yaml"
    bad.write_text(text + "extra: 1\n", "utf-8")
    with pytest.raises(ConfigError, match="unknown key"):
        cd.load_crossday_spec(bad, ROOT)
    bad.write_text(text.replace("arms: [A0, A1, R1, R2, R3, D1]", "arms: [A0, R2]"), "utf-8")
    with pytest.raises(ConfigError, match="reuses the fit"):
        cd.load_crossday_spec(bad, ROOT)


def test_expected_hash_ignores_the_data_path_and_tracks_the_design() -> None:
    spec = make_spec()
    other = replace(spec, raw_dir=Path("/elsewhere"))
    assert cd.expected_unit_hash(spec, "X1", 0) == cd.expected_unit_hash(other, "X1", 0)
    assert cd.expected_unit_hash(spec, "X1", 0) != cd.expected_unit_hash(spec, "X1", 1)
    assert cd.expected_unit_hash(spec, "X1", 0) != cd.expected_unit_hash(spec, "X2", 0)
    assert cd.expected_unit_hash(spec, "X1", 0) != cd.expected_unit_hash(
        replace(spec, threshold_max_fpr=0.02), "X1", 0
    )


@pytest.mark.parametrize("split", ["X0", "X1", "X2"])
def test_plan_is_deterministic_disjoint_and_follows_the_days(split: str) -> None:
    cf, spec = make_frame(), make_spec()
    a, b = cd.plan_unit(cf, spec, split, 1), cd.plan_unit(cf, spec, split, 1)
    for u, v in ((a.fit_idx, b.fit_idx), (a.val_idx, b.val_idx), (a.test_idx, b.test_idx)):
        assert np.array_equal(u, v)
    sets = [set(a.fit_idx), set(a.val_idx), set(a.test_idx)]
    assert not (sets[0] & sets[1] or sets[0] & sets[2] or sets[1] & sets[2])
    assert sum(len(s) for s in sets) == cf.y.size
    if split != "X0":
        train_days = set(DAY_SPLITS[split].train_days)
        assert set(cf.day[a.fit_idx]) <= train_days and set(cf.day[a.val_idx]) <= train_days
        assert set(cf.day[a.test_idx]) == set(DAY_SPLITS[split].test_days)
    else:  # the X0 split depends on the seed, the day splits do not
        assert not np.array_equal(a.test_idx, cd.plan_unit(cf, spec, "X0", 2).test_idx)
    day_plan = cd.plan_unit(cf, spec, "X1", 0), cd.plan_unit(cf, spec, "X1", 2)
    assert np.array_equal(day_plan[0].val_idx, day_plan[1].val_idx)
    ratio = a.val_idx.size / (a.fit_idx.size + a.val_idx.size)
    assert ratio == pytest.approx(0.2, abs=0.02)


def test_fitted_steps_see_only_fit_rows_and_never_select_a_test_only_feature() -> None:
    cf, spec = make_frame(), make_spec()
    plan = cd.plan_unit(cf, spec, "X1", 0)
    cols = list(cf.x.columns)
    feats = cd.fit_m9_features(
        cf.x.iloc[plan.fit_idx], cf.y[plan.fit_idx], cf.family[plan.fit_idx], spec, 0, cols
    )
    xf = feats.transform(cf.x.iloc[plan.fit_idx])
    # the scaler is fitted on the fit rows: they are exactly standardised, val / test rows are not
    assert np.allclose(xf.mean().to_numpy(), 0.0, atol=1e-9)
    assert np.allclose(xf.std(ddof=0).to_numpy(), 1.0, atol=1e-9)
    xt = feats.transform(cf.x.iloc[plan.test_idx])
    assert not np.allclose(xt.mean().to_numpy(), 0.0, atol=1e-3)
    # ``leak`` separates the label only on Thursday / Friday (test rows of X1): it must not rank
    assert "leak" not in feats.mi.selected_columns_
    assert feats.mi_rows == 150 and feats.mi.k == 2
    # the scaler statistics equal those of the selected fit rows alone
    sel = list(feats.mi.selected_columns_)
    raw = cf.x.iloc[plan.fit_idx][sel]
    assert np.allclose(feats.scaler.mean_, raw.mean().to_numpy())


def test_unit_models_fit_on_fit_rows_only_and_test_rows_never_reach_fit() -> None:
    cf, spec = make_frame(), make_spec(operating_threshold=0.5)
    plan = cd.plan_unit(cf, spec, "X1", 0)
    res = cd.run_unit(cf, spec, "X1", 0, build=spy_build)
    assert [a.arm for a in res.arms] == ["A0", "A1", "R1", "R2", "R3", "D1", "decision_tree"]
    assert all(a.error is None for a in res.arms)
    n_fit, n_val, n_test = plan.fit_idx.size, plan.val_idx.size, plan.test_idx.size
    assert len(SpyModel.instances) == 5  # A0, A1, R1, decision_tree, D1: R2 / R3 refit nothing
    for m in SpyModel.instances:
        assert m.fit_x is not None and m.fit_x.shape[0] == n_fit
        assert m.fit_y is not None and m.fit_y.shape[0] == n_fit
        assert np.array_equal(m.fit_y, cf.y[plan.fit_idx])
        sizes = [c.shape[0] for c in m.calls]
        assert sizes.count(n_test) >= 1 and all(s in (n_test, n_val) for s in sizes)
    # the matrix a model is fitted on is the fit rows through steps fitted on the fit rows
    feats = cd.fit_m9_features(
        cf.x.iloc[plan.fit_idx],
        cf.y[plan.fit_idx],
        cf.family[plan.fit_idx],
        spec,
        0,
        list(cf.x.columns),
    )
    expected = feats.transform(cf.x.iloc[plan.fit_idx])
    a1_model = next(m for m in SpyModel.instances if m.kind == "A1")
    assert a1_model.fit_x is not None
    pd.testing.assert_frame_equal(a1_model.fit_x, expected)
    # only the threshold sources are scored on the validation rows
    scored_val = {m.kind: any(c.shape[0] == n_val for c in m.calls) for m in SpyModel.instances}
    assert scored_val == {"A0": False, "A1": True, "R1": True, "decision_tree": False, "D1": False}


def test_threshold_arm_uses_validation_rows_only() -> None:
    cf, spec = make_frame(), make_spec()
    plan = cd.plan_unit(cf, spec, "X2", 1)
    res = cd.run_unit(cf, spec, "X2", 1, build=spy_build)
    r2 = next(a for a in res.arms if a.arm == "R2")
    feats = cd.fit_m9_features(
        cf.x.iloc[plan.fit_idx],
        cf.y[plan.fit_idx],
        cf.family[plan.fit_idx],
        spec,
        1,
        list(cf.x.columns),
    )
    xv = feats.transform(cf.x.iloc[plan.val_idx])
    score_val = 1.0 / (1.0 + np.exp(-xv.iloc[:, 0].to_numpy(dtype=float)))
    expected = select_threshold(cf.y[plan.val_idx], score_val, spec.threshold_max_fpr)
    assert r2.threshold is not None
    assert r2.threshold.threshold == pytest.approx(expected.threshold)
    assert r2.threshold.n_negative == int((cf.y[plan.val_idx] == 0).sum())
    assert r2.operating_threshold == r2.threshold.threshold
    # same fitted scores as A1, so the threshold-free metrics are identical
    a1 = next(a for a in res.arms if a.arm == "A1")
    assert r2.metrics is not None and a1.metrics is not None
    assert r2.metrics.roc_auc == a1.metrics.roc_auc and r2.tpr_at_fpr == a1.tpr_at_fpr
    assert r2.metrics.fpr != a1.metrics.fpr or r2.threshold.threshold == pytest.approx(0.5)


def test_d1_never_sees_the_port_and_other_arms_do() -> None:
    cf, spec = make_frame(), make_spec()
    res = cd.run_unit(cf, spec, "X1", 0, build=spy_build)
    assert (
        PORT not in res.features["noport"]["selected"] + res.features["noport"]["pearson_dropped"]
    )
    assert res.features["noport"]["n_input"] == res.features["full"]["n_input"] - 1
    assert PORT in [c for c, _ in res.features["full"]["mi_ranking"]]
    d1 = next(a for a in res.arms if a.arm == "D1")
    assert d1.feature_set == "noport"


def test_family_recall_flags_seen_and_unseen_families() -> None:
    cf, spec = make_frame(), make_spec()
    res = cd.run_unit(cf, spec, "X1", 0, build=spy_build)
    a1 = next(a for a in res.arms if a.arm == "A1")
    fams = {f["family"]: f for f in a1.families}
    assert set(fams) == {"Web", "Bot"}  # attack families present in the Thursday / Friday test rows
    assert not fams["Web"]["seen"] and fams["Web"]["n_fit"] == 0
    assert fams["Web"]["n"] == 60 and fams["Bot"]["n"] == 60
    res2 = cd.run_unit(cf, spec, "X2", 0, build=spy_build)
    assert {f["family"] for f in res2.arms[1].families} == {"Bot"}
    res0 = cd.run_unit(cf, spec, "X0", 0, build=spy_build)
    assert all(f["seen"] for f in res0.arms[1].families)


def test_unit_run_is_deterministic_and_log_is_valid_json(tmp_path: Path) -> None:
    cf, spec = make_frame(), make_spec()
    r1 = cd.run_unit(cf, spec, "X1", 2, build=spy_build)
    r2 = cd.run_unit(cf, spec, "X1", 2, build=spy_build)
    p1 = cd.unit_log_payload(r1, {"python": "x"}, {"commit": "c", "branch": "b", "dirty": False})
    p2 = cd.unit_log_payload(r2, {"python": "x"}, {"commit": "c", "branch": "b", "dirty": False})
    for p in (p1, p2):
        for key in ("seconds",):
            p.pop(key)
        for arm in p["arms"]:
            arm["fit_seconds"] = arm["predict_seconds"] = 0
    assert p1 == p2
    path = cd.write_unit_log(r1, tmp_path, {"python": "x"}, {"commit": "c", "dirty": False})
    assert path.name == f"m9_X1_seed2_{r1.config_hash[:16]}.json"
    assert '"NOT RUN"' not in path.read_text("utf-8")


def test_a_failing_model_is_not_run_and_its_threshold_arm_says_why() -> None:
    cf, spec = make_frame(), make_spec()

    def build(kind: str, seed: int, n_jobs: int, n_neg: int, n_pos: int) -> SpyModel:
        if kind == "A1":
            raise RuntimeError("boom")
        return SpyModel(kind)

    res = cd.run_unit(cf, spec, "X1", 0, build=build)
    by = {a.arm: a for a in res.arms}
    assert by["A1"].error == "RuntimeError: boom" and by["A1"].metrics is None
    assert by["R2"].error is not None and "A1" in by["R2"].error
    assert by["R1"].error is None and by["R3"].error is None and by["A0"].error is None


def test_counts_only_trains_nothing() -> None:
    cf, spec = make_frame(), make_spec()
    res = cd.run_unit(cf, spec, "X1", 0, build=spy_build, counts_only=True)
    assert res.arms == [] and not SpyModel.instances
    assert res.counts["test"]["n"] == int(np.isin(cf.day, ["Thursday", "Friday"]).sum())
    assert set(res.counts) == {"fit", "validation", "test"}
    fc = cd.frame_counts(cf)
    assert fc["rows"] == cf.y.size and sum(fc["per_day"].values()) == cf.y.size
    assert fc["per_day_family"]["Friday|Bot"] == 60


def test_default_build_makes_the_registered_models() -> None:
    from apt_ids.models.hybrid import HybridCombo, HybridProbaAvg

    assert isinstance(cd.default_build("A0", 0, 1, 10, 10), HybridCombo)
    a1 = cd.default_build("A1", 0, 1, 10, 10)
    assert isinstance(a1, HybridProbaAvg)
    r1 = cd.default_build("R1", 0, 1, 90, 10)
    assert isinstance(r1, HybridProbaAvg)
    assert r1.base_models[0].class_weight == "balanced_subsample"
    assert r1.base_models[1].scale_pos_weight == pytest.approx(9.0)
    assert a1.base_models[1].scale_pos_weight is None
    assert (
        cd.default_build("random_forest", 0, 1, 10, 10).__class__.__name__ == "EstimatorClassifier"
    )


def test_the_real_builders_run_end_to_end_on_the_synthetic_frame() -> None:
    cf, spec = make_frame(30), make_spec()
    res = cd.run_unit(cf, spec, "X2", 0, n_jobs=1)
    assert all(a.error is None for a in res.arms), [a.error for a in res.arms]
    a0 = next(a for a in res.arms if a.arm == "A0")
    assert a0.notes and "F1/DEV-28" in a0.notes[0]
    r3 = next(a for a in res.arms if a.arm == "R3")
    assert r3.threshold is not None and r3.metrics is not None
