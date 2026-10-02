"""bench.harness on a synthetic NSL-KDD-shaped dataset: run orders, leakage spies, model inputs."""

from __future__ import annotations

from typing import Any

import pandas as pd
import pytest
from bench_fixtures import FAST, config, make_dataset

from apt_ids.bench import harness
from apt_ids.bench.harness import forbidden_columns, prepare_s2
from apt_ids.eval.metrics import COMBO_PROBA_NOTE
from apt_ids.models import ModelConfig, ModelInputError, create
from apt_ids.models.base import Classifier
from apt_ids.split.splitters import honest_mode_folds, paper_mode_split


class _Recorder:
    """Patches the harness's steps with recording subclasses (the leakage spy)."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.fits: dict[str, list[pd.DataFrame]] = {"pearson": [], "mi": [], "scaler": []}
        self.smote_in: list[pd.DataFrame] = []
        self.smote_out: list[pd.DataFrame] = []
        self.smote_out_y: list[pd.Series] = []
        rec = self

        class SpyPearson(harness.PearsonFilter):
            def fit(self, x: pd.DataFrame, y: pd.Series | None = None) -> Any:
                rec.fits["pearson"].append(x.copy())
                return super().fit(x, y)

        class SpyMI(harness.MutualInfoSelector):
            def fit(self, x: pd.DataFrame, y: pd.Series | None = None) -> Any:
                rec.fits["mi"].append(x.copy())
                return super().fit(x, y)

        class SpyScaler(harness.Standardizer):
            def fit(self, x: pd.DataFrame, y: pd.Series | None = None) -> Any:
                rec.fits["scaler"].append(x.copy())
                return super().fit(x, y)

        real_smote = harness.smote_tomek

        def spy_smote(x: pd.DataFrame, y: pd.Series, seed: int) -> Any:
            rec.smote_in.append(x.copy())
            out = real_smote(x, y, seed)
            rec.smote_out.append(out[0].copy())
            rec.smote_out_y.append(out[1].copy())
            return out

        monkeypatch.setattr(harness, "PearsonFilter", SpyPearson)
        monkeypatch.setattr(harness, "MutualInfoSelector", SpyMI)
        monkeypatch.setattr(harness, "Standardizer", SpyScaler)
        monkeypatch.setattr(harness, "smote_tomek", spy_smote)


# ------------------------------------------------------------------------------- paper_mode
def test_paper_mode_balances_the_full_data_then_fits_on_train_rows_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ds, cfg, seed = make_dataset(), config(), 3
    prep = prepare_s2(ds, cfg, seed)
    rec = _Recorder(monkeypatch)
    result = harness.run_paper_mode(ds, cfg, seed)

    # SMOTETomek ran once, on every S2 row (balancing precedes the split: DEV-01's leak).
    assert len(rec.smote_in) == 1
    pd.testing.assert_frame_equal(rec.smote_in[0], prep.x)

    # The split is drawn from the balanced rows; every fitted step sees exactly the TRAIN rows.
    x_bal, y_bal = rec.smote_out[0], rec.smote_out_y[0]
    split = paper_mode_split(y_bal.to_numpy(), seed, cfg.test_size)
    assert split.n_train + split.n_test == len(x_bal)
    pd.testing.assert_frame_equal(rec.fits["pearson"][0], x_bal.iloc[split.train_idx])
    assert list(rec.fits["mi"][0].index) == list(split.train_idx)
    assert list(rec.fits["scaler"][0].index) == list(split.train_idx)
    test_rows = set(split.test_idx.tolist())
    for step in ("pearson", "mi", "scaler"):
        assert test_rows.isdisjoint(rec.fits[step][0].index)
    fold = result.folds[0]
    assert fold.fold is None and (fold.n_train, fold.n_test) == (split.n_train, split.n_test)


def test_paper_mode_stage_counts_and_balance(monkeypatch: pytest.MonkeyPatch) -> None:
    ds, cfg = make_dataset(), config()
    result = harness.run_paper_mode(ds, cfg, 0)
    stages = {s.stage: s for s in result.stages}
    assert list(stages) == ["S0", "S1", "S2", "S3", "S4_train", "S4_test"]
    assert stages["S0"].n == len(ds.frame) == stages["S1"].n  # f = 1.0 keeps every row
    assert stages["S2"].n <= stages["S1"].n
    assert stages["S3"].label_counts["0"] == stages["S3"].label_counts["1"]  # SMOTETomek: .5
    assert stages["S4_train"].n + stages["S4_test"].n == stages["S3"].n
    assert stages["S0"].category_counts is not None


def test_paper_mode_drops_the_correlated_column_on_train_only() -> None:
    result = harness.run_paper_mode(make_dataset(), config(), 0)
    feats = result.folds[0].features
    assert "f7" in feats.pearson_dropped and "f0" not in feats.pearson_dropped
    assert len(feats.selected) <= 5 and "f7" not in feats.selected


# ------------------------------------------------------------------------------ honest_mode
def test_honest_arm_u_never_balances_and_fits_on_train_fold_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ds, cfg, seed = make_dataset(), config(n_folds=4), 0
    prep = prepare_s2(ds, cfg, seed)
    rec = _Recorder(monkeypatch)
    result = harness.run_honest_mode(ds, cfg, seed, "U")

    assert rec.smote_in == []  # arm U: no resampler call at all
    folds = list(honest_mode_folds(prep.y.to_numpy(), seed, cfg.n_folds))
    assert len(result.folds) == len(folds) == 4
    for i, split in enumerate(folds):
        train_labels = prep.x.index[split.train_idx]
        test_labels = prep.x.index[split.test_idx]
        for step in ("pearson", "mi", "scaler"):
            assert list(rec.fits[step][i].index) == list(train_labels)
            assert set(test_labels).isdisjoint(rec.fits[step][i].index)
        # the test fold keeps its natural class distribution
        assert result.folds[i].test_label_counts == {
            str(k): int(v)
            for k, v in prep.y.iloc[split.test_idx].value_counts().sort_index().items()
        }
        assert result.folds[i].balance is None


def test_honest_arm_b_balances_the_train_fold_only(monkeypatch: pytest.MonkeyPatch) -> None:
    ds, cfg, seed = make_dataset(), config(n_folds=4), 1
    prep = prepare_s2(ds, cfg, seed)
    rec = _Recorder(monkeypatch)
    result = harness.run_honest_mode(ds, cfg, seed, "B")

    folds = list(honest_mode_folds(prep.y.to_numpy(), seed, cfg.n_folds))
    assert len(rec.smote_in) == len(folds)
    for i, split in enumerate(folds):
        # SMOTETomek saw exactly the train fold's rows, none of the test fold's
        assert list(rec.smote_in[i].index) == list(prep.x.index[split.train_idx])
        assert set(prep.x.index[split.test_idx]).isdisjoint(rec.smote_in[i].index)
        # the fitted steps saw the balanced train fold, nothing else
        pd.testing.assert_frame_equal(rec.fits["pearson"][i], rec.smote_out[i])
        # the test fold is untouched: natural counts, not balanced
        test_counts = result.folds[i].test_label_counts
        assert test_counts == {
            str(k): int(v)
            for k, v in prep.y.iloc[split.test_idx].value_counts().sort_index().items()
        }
        assert test_counts["0"] != test_counts["1"]
        train_counts = result.folds[i].train_label_counts
        assert train_counts["0"] == train_counts["1"]
        assert result.folds[i].balance is not None


def test_honest_and_paper_mode_use_different_row_sets() -> None:
    ds, cfg = make_dataset(), config()
    paper = harness.run_paper_mode(ds, cfg, 0)
    honest = harness.run_honest_mode(ds, cfg, 0, "U")
    assert paper.folds[0].n_test != honest.folds[0].n_test
    assert paper.folds[0].n_train != honest.folds[0].n_train


def test_honest_summary_has_one_value_per_fold_and_paper_has_std_none() -> None:
    ds, cfg = make_dataset(), config()
    honest = harness.run_honest_mode(ds, cfg, 0, "U").summary()
    assert set(honest) == set(FAST)
    assert honest["decision_tree"]["f1"].n == cfg.n_folds
    assert honest["decision_tree"]["roc_auc"].mean is not None
    paper = harness.run_paper_mode(ds, cfg, 0).summary()
    assert paper["decision_tree"]["f1"].n == 1 and paper["decision_tree"]["f1"].std is None


def test_runs_are_deterministic_given_the_seed() -> None:
    ds, cfg = make_dataset(), config()
    a = harness.run_paper_mode(ds, cfg, 5)
    b = harness.run_paper_mode(ds, cfg, 5)
    assert a.config_hash == b.config_hash
    for oa, ob in zip(a.folds[0].models, b.folds[0].models, strict=True):
        assert oa.metrics == ob.metrics
    assert harness.run_paper_mode(ds, cfg, 6).config_hash != a.config_hash


# ------------------------------------------------------- metadata / label never reach a model
def test_forbidden_columns_cover_metadata_label_raw_label_and_category() -> None:
    names = set(forbidden_columns(make_dataset()))
    assert names == {"source_file", "meta_num", "label", "raw", "category"}


@pytest.mark.parametrize("mode", ["paper", "honest"])
def test_no_metadata_or_label_column_ever_reaches_a_model(
    monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    ds, cfg = make_dataset(), config()
    seen: list[tuple[ModelConfig, list[str], list[str]]] = []
    real_create = harness.create

    def spy_create(name: str, model_cfg: ModelConfig | None, seed: int) -> Classifier:
        clf = real_create(name, model_cfg, seed)
        assert model_cfg is not None
        inner = clf

        class Spy:
            def fit(self, x: Any, y: Any) -> Any:
                seen.append((model_cfg, [str(c) for c in x.columns], []))
                inner.fit(x, y)
                return self

            def predict(self, x: Any) -> Any:
                seen.append((model_cfg, [], [str(c) for c in x.columns]))
                return inner.predict(x)

            def predict_proba(self, x: Any) -> Any:
                return inner.predict_proba(x)

        return Spy()  # type: ignore[return-value]

    monkeypatch.setattr(harness, "create", spy_create)
    if mode == "paper":
        harness.run_paper_mode(ds, cfg, 0)
    else:
        harness.run_honest_mode(ds, cfg, 0, "U")

    banned = set(forbidden_columns(ds))
    assert seen
    for model_cfg, fit_cols, predict_cols in seen:
        assert set(model_cfg.forbidden_columns) == banned
        assert banned.isdisjoint(fit_cols) and banned.isdisjoint(predict_cols)
        assert all(c.startswith(("f", "proto")) for c in fit_cols)


def test_a_model_built_by_the_harness_rejects_a_numeric_metadata_column() -> None:
    ds = make_dataset()
    cfg = ModelConfig(forbidden_columns=forbidden_columns(ds))
    x = ds.frame[["f0", "f1", "meta_num"]]  # numeric, finite - but metadata
    with pytest.raises(ModelInputError, match="forbidden"):
        create("decision_tree", cfg, 0).fit(x, ds.frame["label"])
    with pytest.raises(ModelInputError, match="forbidden"):
        create("random_forest", cfg, 0).fit(ds.frame[["f0", "label"]], ds.frame["label"])


# ------------------------------------------------------------------- NOT RUN and bad input
def test_a_failing_model_is_recorded_as_not_run_not_dropped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_create = harness.create

    def flaky(name: str, model_cfg: ModelConfig | None, seed: int) -> Classifier:
        if name == "naive_bayes":
            raise RuntimeError("boom")
        return real_create(name, model_cfg, seed)

    monkeypatch.setattr(harness, "create", flaky)
    result = harness.run_paper_mode(make_dataset(), config(), 0)
    by_name = {o.model: o for o in result.folds[0].models}
    assert set(by_name) == set(FAST)  # nothing silently dropped
    assert by_name["naive_bayes"].metrics is None
    assert by_name["naive_bayes"].error == "RuntimeError: boom"
    assert by_name["decision_tree"].metrics is not None
    assert result.not_run() == {"naive_bayes": "RuntimeError: boom"}
    assert "naive_bayes" not in result.summary()


def test_unknown_model_name_fails_before_any_work() -> None:
    with pytest.raises(KeyError, match="nope"):
        harness.run_paper_mode(make_dataset(), config(("nope",)), 0)


def test_hybrid_combo_row_carries_the_proba_disagreement_flag() -> None:
    result = harness.run_paper_mode(make_dataset(), config(("hybrid_combo", "decision_tree")), 0)
    by_name = {o.model: o for o in result.folds[0].models}
    combo = by_name["hybrid_combo"].metrics
    assert combo is not None and COMBO_PROBA_NOTE in combo.notes
    tree = by_name["decision_tree"].metrics
    assert tree is not None and tree.notes == ()
