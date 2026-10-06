"""The M6b analysis runs: paired arms H0 / H1 / L*, prevalence-matched views, `Dst Port` ablation.

Implements docs/DEVIATIONS.md DEV-33 (frozen before any M6b number). One *unit* is one dataset, one
fold seed ``s`` and one variant:

* ``main``: the frozen S2 frame (``harness.prepare_s2``) is split by ``honest_mode_folds(y, s, 5)``
  and three arms are trained per fold from the SAME real-row fold assignment:
  ``H0`` (real train rows, no balancing), ``H1`` (SMOTETomek on the real train rows only) and
  ``L`` ("L*", the paper's protocol with paired folds: SMOTETomek on the FULL frame first, synthetic
  rows dealt to folds at random, train on every resampled row outside the test fold). Every arm
  fits Pearson -> MI -> scaler on its own TRAIN rows only (``harness.fit_feature_steps``), fits
  each model once and scores row subsets ("views") of one test matrix: ``natural`` and ``P`` for
  H0 / H1; ``all`` (real + synthetic), ``real`` and ``real_P`` for L*.
* ``ablation`` (CIC-IDS2017 and CSE-CIC-IDS2018 only): the same arms H0 and L* with the dataset's
  port column removed from the feature matrix before SMOTETomek and before any selection, plus the
  single-feature check (``H0_port_only``: decision tree and XGBoost on the port column alone, no
  selection step).

Nothing here tunes anything or retries a model: a model that raises is NOT RUN with its reason.
This module owns the M6b run order; it never changes the M5 orders in ``bench/harness.py``.
"""

from __future__ import annotations

import json
import time
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Literal, cast

import numpy as np
import numpy.typing as npt
import pandas as pd
import yaml

from apt_ids.balance.smote_tomek import MarkedResample, smote_tomek, smote_tomek_marked
from apt_ids.bench.harness import (
    FeatureReport,
    PipelineConfig,
    StageCount,
    fit_feature_steps,
    forbidden_columns,
    prepare_s2,
    run_config_dict,
)
from apt_ids.data.contract import LoadedDataset
from apt_ids.eval.metrics import COMBO_PROBA_NOTE, MetricsRow, balanced_accuracy
from apt_ids.eval.run_classifier import run_classifier_views
from apt_ids.models.registry import REGISTRY, ModelConfig, create
from apt_ids.split.splitters import (
    honest_mode_folds,
    prevalence_matched_indices,
    synthetic_fold_assignment,
)
from apt_ids.util.config import ConfigError
from apt_ids.util.logging import get_logger
from apt_ids.util.serialization import config_hash

_log = get_logger(__name__)

DESIGN = "m6b-1"
SCHEMA_VERSION = 1

Variant = Literal["main", "ablation"]
VARIANTS: tuple[Variant, ...] = ("main", "ablation")
IntArray = npt.NDArray[np.int64]

# Metrics reported per (dataset, model, arm, view), in log order (DEV-33 item 4).
REPORTED_METRICS: tuple[str, ...] = (
    "f1",
    "precision",
    "recall",
    "specificity",
    "balanced_accuracy",
    "roc_auc",
    "pr_auc",
)
MODEL_NOTES: dict[str, tuple[str, ...]] = {"hybrid_combo": (COMBO_PROBA_NOTE,)}


# -------------------------------------------------------------------------------------- spec
@dataclass(frozen=True)
class DatasetSpec:
    """One dataset of the analysis: its frozen M5 study YAML and its port column (or ``None``)."""

    study: Path
    port_column: str | None


@dataclass(frozen=True)
class AnalysisSpec:
    """``configs/m6b_analysis.yaml``: what the M6b runs cover (DEV-33 items 1, 7, 8)."""

    design: str
    datasets: dict[str, DatasetSpec]
    fold_seeds: tuple[int, ...]
    models: tuple[str, ...]
    seed_restricted: dict[str, tuple[int, ...]]
    single_feature_models: tuple[str, ...]

    def models_for(self, seed: int) -> tuple[str, ...]:
        """The analysis models that run at ``seed`` (``mlp`` only at its listed seeds)."""
        return tuple(
            m
            for m in self.models
            if m not in self.seed_restricted or seed in self.seed_restricted[m]
        )

    def single_feature_models_for(self, seed: int) -> tuple[str, ...]:
        return tuple(m for m in self.single_feature_models if m in self.models_for(seed))


_SPEC_KEYS = frozenset(
    {"design", "datasets", "fold_seeds", "models", "seed_restricted", "single_feature_models"}
)


def _names(value: Any, key: str) -> tuple[str, ...]:
    ok = (
        isinstance(value, list)
        and value
        and all(isinstance(v, str) and v for v in value)
        and len(set(value)) == len(value)
    )
    if not ok:
        raise ConfigError(f"{key}: must be a non-empty list of distinct names, got {value!r}")
    return tuple(cast(list[str], value))


def _ints(value: Any, key: str) -> tuple[int, ...]:
    ok = (
        isinstance(value, list)
        and value
        and all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in value)
        and len(set(value)) == len(value)
    )
    if not ok:
        raise ConfigError(f"{key}: must be a non-empty list of distinct ints >= 0, got {value!r}")
    return tuple(cast(list[int], value))


def parse_analysis_spec(data: Any, base: Path) -> AnalysisSpec:
    """Validate the analysis YAML mapping; relative study paths resolve against ``base``."""
    if not isinstance(data, dict):
        raise ConfigError("analysis config: top level must be a mapping")
    unknown = sorted(set(data) - _SPEC_KEYS)
    missing = sorted(_SPEC_KEYS - set(data))
    if unknown or missing:
        raise ConfigError(f"analysis config: unknown keys {unknown}, missing keys {missing}")
    if data["design"] != DESIGN:
        raise ConfigError(f"design: expected {DESIGN!r}, got {data['design']!r}")
    raw = data["datasets"]
    if not isinstance(raw, dict) or not raw:
        raise ConfigError("datasets: must be a non-empty mapping")
    datasets: dict[str, DatasetSpec] = {}
    for name, entry in raw.items():
        if not isinstance(entry, dict) or set(entry) != {"study", "port_column"}:
            raise ConfigError(f"datasets.{name}: needs exactly the keys study and port_column")
        port = entry["port_column"]
        if port is not None and not (isinstance(port, str) and port):
            raise ConfigError(f"datasets.{name}.port_column: a name or null, got {port!r}")
        datasets[str(name)] = DatasetSpec(base / str(entry["study"]), port)
    models = _names(data["models"], "models")
    unknown_models = [m for m in models if m not in REGISTRY]
    if unknown_models:
        raise ConfigError(f"models: not registered: {unknown_models}")
    restricted_raw = data["seed_restricted"]
    if not isinstance(restricted_raw, dict):
        raise ConfigError("seed_restricted: must be a mapping model -> seeds")
    restricted = {str(m): _ints(v, f"seed_restricted.{m}") for m, v in restricted_raw.items()}
    stray = [m for m in restricted if m not in models]
    if stray:
        raise ConfigError(f"seed_restricted: not analysis models: {stray}")
    single = _names(data["single_feature_models"], "single_feature_models")
    stray_single = [m for m in single if m not in models]
    if stray_single:
        raise ConfigError(f"single_feature_models: not analysis models: {stray_single}")
    return AnalysisSpec(
        design=DESIGN,
        datasets=datasets,
        fold_seeds=_ints(data["fold_seeds"], "fold_seeds"),
        models=models,
        seed_restricted=restricted,
        single_feature_models=single,
    )


def load_analysis_spec(path: Path, base: Path | None = None) -> AnalysisSpec:
    """Load ``path``; study paths are relative to ``base`` (default: the YAML's parent's parent)."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: invalid YAML: {exc}") from exc
    return parse_analysis_spec(data, base if base is not None else path.resolve().parent.parent)


# -------------------------------------------------------------------------------------- plan
@dataclass(frozen=True)
class FoldPlan:
    """Row indices of one fold, shared by every arm (DEV-33 item 2).

    ``train_idx`` / ``test_idx`` are positions in the S2 frame; ``p_local`` are positions *within*
    ``test_idx`` of the prevalence-matched rows. ``leak_train`` / ``leak_test`` are positions in the
    L* resampled frame (``None`` when no leaky arm is planned).
    """

    fold: int
    train_idx: IntArray
    test_idx: IntArray
    p_local: IntArray
    leak_train: IntArray | None
    leak_test: IntArray | None

    @property
    def p_idx(self) -> IntArray:
        """S2 positions of the prevalence-matched rows."""
        return self.test_idx[self.p_local]


def plan_folds(
    y: npt.NDArray[np.integer], seed: int, k: int, marked: MarkedResample | None
) -> list[FoldPlan]:
    """Fold plans from the S2 labels; with ``marked`` the L* train / test positions as well.

    Real rows of the resampled frame take the fold of their source row; each surviving synthetic
    row takes a seeded, equal-share fold (``synthetic_fold_assignment``). The real-row fold
    assignment is ``honest_mode_folds(y, seed, k)`` itself, so every arm sees the same real test
    rows (DEV-33 item 2).
    """
    splits = list(honest_mode_folds(y, seed, k))
    res_fold: IntArray | None = None
    if marked is not None:
        fold_of = np.full(len(y), -1, dtype=np.int64)
        for sp in splits:
            assert sp.fold is not None  # honest_mode_folds numbers its folds
            fold_of[sp.test_idx] = sp.fold
        res_fold = np.full(len(marked.y), -1, dtype=np.int64)
        real = ~marked.is_synthetic
        res_fold[real] = fold_of[marked.source_index[real]]
        syn = np.flatnonzero(marked.is_synthetic)
        res_fold[syn] = synthetic_fold_assignment(marked.y.to_numpy()[syn], k, seed)
    plans: list[FoldPlan] = []
    for sp in splits:
        assert sp.fold is not None
        p_local = prevalence_matched_indices(y[sp.test_idx], 1000 * seed + sp.fold)
        leak_train = leak_test = None
        if res_fold is not None:
            leak_train = np.flatnonzero(res_fold != sp.fold).astype(np.int64)
            leak_test = np.flatnonzero(res_fold == sp.fold).astype(np.int64)
        plans.append(FoldPlan(sp.fold, sp.train_idx, sp.test_idx, p_local, leak_train, leak_test))
    return plans


# ------------------------------------------------------------------------------------ records
@dataclass(frozen=True)
class ModelViews:
    """One model fitted once on one arm's train rows, with metrics per view (or NOT RUN)."""

    model: str
    views: dict[str, MetricsRow] | None
    fit_seconds: float
    predict_seconds: float
    error: str | None = None


@dataclass(frozen=True)
class ArmFold:
    """One arm on one fold: sizes, what the fitted steps kept, and every model's views."""

    arm: str
    n_train: int
    train_label_counts: dict[str, int]
    view_counts: dict[str, dict[str, int]]
    features: FeatureReport | None
    step_seconds: dict[str, float]
    models: tuple[ModelViews, ...]


@dataclass(frozen=True)
class FoldRecord:
    """One fold: real test counts, P counts, L* composition, and the arms."""

    fold: int
    n_real_test: int
    real_test_counts: dict[str, int]
    p_counts: dict[str, int]
    leak: dict[str, int] | None
    arms: tuple[ArmFold, ...]


@dataclass(frozen=True)
class UnitResult:
    """One (dataset, fold seed, variant) unit: what a ``m6b_*.json`` log records."""

    dataset: str
    variant: Variant
    seed: int
    config: dict[str, Any]
    config_hash: str
    stages: tuple[StageCount, ...]
    s2_columns: tuple[str, ...]
    resample: dict[str, Any] | None
    folds: tuple[FoldRecord, ...]
    seconds: float
    step_seconds: dict[str, float]


# ------------------------------------------------------------------------------------ helpers
def _counts(y: npt.NDArray[np.integer] | pd.Series) -> dict[str, int]:
    values, counts = np.unique(np.asarray(y), return_counts=True)
    return {str(int(v)): int(c) for v, c in zip(values, counts, strict=True)}


def _resample_record(marked: MarkedResample) -> dict[str, Any]:
    r = marked.report
    return {
        "n_before": {str(k): v for k, v in r.n_before.items()},
        "n_after": {str(k): v for k, v in r.n_after.items()},
        "n_final": r.n_total_after,
        "synthetic_created": r.synthetic,
        "synthetic_kept": marked.n_synthetic,
        "synthetic_removed": marked.synthetic_removed,
        "real_kept": marked.n_real,
        "real_removed": marked.real_removed,
        "tomek_links": r.tomek_links_removed,
    }


def _score_arm(
    arm: str,
    x_train: pd.DataFrame,
    y_train: pd.Series,
    x_test: pd.DataFrame,
    y_test: pd.Series,
    views: Mapping[str, IntArray],
    models: Sequence[str],
    cfg: PipelineConfig,
    seed: int,
    model_cfg: ModelConfig,
    use_steps: bool = True,
) -> ArmFold:
    """Fit the feature steps (unless ``use_steps`` is off) and every model on the train rows only.

    Each model is fitted once; ``views`` maps a view name to rows of ``x_test`` (DEV-33 item 3).
    A model that raises is recorded as NOT RUN with the reason, never retried (DEV-29 item 7).
    """
    report: FeatureReport | None = None
    seconds: dict[str, float] = {}
    x_tr, x_te = x_train, x_test
    if use_steps:
        steps, x_tr = fit_feature_steps(x_train, y_train, cfg, seed)
        x_te = steps.transform(x_test)
        report, seconds = steps.report, steps.seconds
    outcomes: list[ModelViews] = []
    for name in models:
        t0 = time.perf_counter()
        try:
            clf = create(name, model_cfg, seed)
            run = run_classifier_views(
                clf, x_tr, y_train, x_te, y_test, views, MODEL_NOTES.get(name, ())
            )
        except Exception as exc:  # noqa: BLE001 - recorded as NOT RUN, never swallowed
            msg = f"{type(exc).__name__}: {exc}"
            _log.error("model %s NOT RUN (%s): %s", name, arm, msg)
            outcomes.append(ModelViews(name, None, time.perf_counter() - t0, 0.0, msg))
            continue
        outcomes.append(ModelViews(name, run.metrics, run.fit_seconds, run.predict_seconds))
        _log.info(
            "%s %s: f1(%s)=%s", arm, name, next(iter(views)), run.metrics[next(iter(views))].f1
        )
    y_te = y_test.to_numpy()
    view_counts = {
        v: {"n": int(idx.size), "n_pos": int((y_te[idx] == 1).sum())} for v, idx in views.items()
    }
    return ArmFold(
        arm,
        len(y_train),
        _counts(y_train),
        view_counts,
        report,
        seconds,
        tuple(outcomes),
    )


def _h_views(plan: FoldPlan) -> dict[str, IntArray]:
    return {"natural": np.arange(plan.test_idx.size, dtype=np.int64), "P": plan.p_local}


def _port_column(variant: Variant, port: str | None, x: pd.DataFrame, dataset: str) -> str | None:
    if variant == "main":
        return None
    if port is None:
        raise ConfigError(f"{dataset}: has no port column in the model matrix; no ablation")
    if port not in x.columns:
        raise ConfigError(f"{dataset}: port column {port!r} is not in the S2 feature matrix")
    return port


def unit_config(
    cfg: PipelineConfig,
    spec: AnalysisSpec,
    dataset: str,
    variant: Variant,
    seed: int,
    model_cfg: ModelConfig,
) -> dict[str, Any]:
    """The hashed configuration of one unit (no machine-specific path)."""
    base = run_config_dict(
        replace(cfg, model_names=spec.models_for(seed)), "honest", "U", seed, model_cfg
    )
    return {
        "design": DESIGN,
        "variant": variant,
        "seed": seed,
        "pipeline": base["pipeline"],
        "model_config": base["model_config"],
        "port_column": spec.datasets[dataset].port_column if variant == "ablation" else None,
        "single_feature_models": list(spec.single_feature_models_for(seed))
        if variant == "ablation"
        else [],
    }


@dataclass(frozen=True)
class UnitFrame:
    """The S2 matrix of one unit. ``x`` has no port column in the ablation variant; ``port`` names
    the removed column and ``port_values`` holds it (aligned with ``x``) for the single-feature
    check; both are ``None`` for ``main``."""

    x: pd.DataFrame
    y: pd.Series
    stages: tuple[StageCount, ...]
    seconds: dict[str, float]
    port: str | None
    port_values: pd.Series | None


def prepare_unit(
    ds: LoadedDataset,
    cfg: PipelineConfig,
    spec: AnalysisSpec,
    dataset: str,
    variant: Variant,
    seed: int,
) -> UnitFrame:
    """S2 feature matrix and labels for the unit; the port column is dropped for ``ablation``.

    The column is removed before any resampling or selection (DEV-33 item 8).
    """
    prep = prepare_s2(ds, cfg, seed)
    x, y = prep.x, prep.y
    port = _port_column(variant, spec.datasets[dataset].port_column, x, dataset)
    if port is None:
        return UnitFrame(x, y, prep.stages, dict(prep.step_seconds), None, None)
    return UnitFrame(x.drop(columns=[port]), y, prep.stages, dict(prep.step_seconds), port, x[port])


def _fold_record(
    frame: UnitFrame,
    plan: FoldPlan,
    marked: MarkedResample | None,
    arms: Sequence[str],
    models: Sequence[str],
    single: Sequence[str],
    cfg: PipelineConfig,
    seed: int,
    model_cfg: ModelConfig,
    counts_only: bool,
) -> FoldRecord:
    """Every arm of one fold (or, with ``counts_only``, only the fold's counts)."""
    x, y = frame.x, frame.y
    x_te, y_te = x.iloc[plan.test_idx], y.iloc[plan.test_idx]
    leak: dict[str, int] | None = None
    if marked is not None and plan.leak_train is not None and plan.leak_test is not None:
        n_real = int((marked.source_index[plan.leak_test] >= 0).sum())
        leak = {
            "n_train": int(plan.leak_train.size),
            "n_test_all": int(plan.leak_test.size),
            "n_test_real": n_real,
            "n_test_synthetic": int(plan.leak_test.size) - n_real,
            "tomek_removed_real_test": int(plan.test_idx.size) - n_real,
        }
    done: list[ArmFold] = []
    if not counts_only:
        x_tr, y_tr = x.iloc[plan.train_idx], y.iloc[plan.train_idx]
        for arm in arms:
            if arm == "H0":
                done.append(
                    _score_arm(
                        arm, x_tr, y_tr, x_te, y_te, _h_views(plan), models, cfg, seed, model_cfg
                    )
                )
            elif arm == "H1":
                x_bal, y_bal, _ = smote_tomek(x_tr, y_tr, seed)  # the real train fold only
                done.append(
                    _score_arm(
                        arm, x_bal, y_bal, x_te, y_te, _h_views(plan), models, cfg, seed, model_cfg
                    )
                )
            else:
                assert marked is not None
                done.append(_run_leaky(marked, plan, models, cfg, seed, model_cfg))
        if frame.port_values is not None and single:
            # The port column alone: no Pearson, MI or scaler (DEV-33 item 8).
            pv = frame.port_values.to_frame()
            done.append(
                _score_arm(
                    "H0_port_only",
                    pv.iloc[plan.train_idx],
                    y_tr,
                    pv.iloc[plan.test_idx],
                    y_te,
                    _h_views(plan),
                    single,
                    cfg,
                    seed,
                    model_cfg,
                    use_steps=False,
                )
            )
    return FoldRecord(
        plan.fold,
        int(plan.test_idx.size),
        _counts(y_te),
        _counts(y_te.to_numpy()[plan.p_local]),
        leak,
        tuple(done),
    )


def run_unit(
    ds: LoadedDataset,
    cfg: PipelineConfig,
    spec: AnalysisSpec,
    dataset: str,
    variant: Variant,
    seed: int,
    *,
    counts_only: bool = False,
) -> UnitResult:
    """Run one unit (or, with ``counts_only``, only its plan: counts, no model, no metric)."""
    t_start = time.perf_counter()
    models = spec.models_for(seed)
    model_cfg = ModelConfig(n_jobs=cfg.n_jobs, forbidden_columns=forbidden_columns(ds))
    config = unit_config(cfg, spec, dataset, variant, seed, model_cfg)
    frame = prepare_unit(ds, cfg, spec, dataset, variant, seed)
    seconds = dict(frame.seconds)
    arms = ("H0", "H1", "L") if variant == "main" else ("H0", "L")
    single = spec.single_feature_models_for(seed) if variant == "ablation" else ()

    t0 = time.perf_counter()
    marked = smote_tomek_marked(frame.x, frame.y, seed)  # FULL frame, before any fold
    seconds["smote_tomek_full"] = time.perf_counter() - t0
    resample = _resample_record(marked)
    plans = plan_folds(frame.y.to_numpy(), seed, cfg.n_folds, marked)

    folds: list[FoldRecord] = []
    for plan in plans:
        folds.append(
            _fold_record(
                frame, plan, marked, arms, models, single, cfg, seed, model_cfg, counts_only
            )
        )
        _log.info("unit %s %s s%d fold %d done", dataset, variant, seed, plan.fold)
    return UnitResult(
        dataset,
        variant,
        seed,
        config,
        config_hash(config),
        frame.stages,
        tuple(str(c) for c in frame.x.columns),
        resample,
        tuple(folds),
        time.perf_counter() - t_start,
        seconds,
    )


def _run_leaky(
    marked: MarkedResample,
    plan: FoldPlan,
    models: Sequence[str],
    cfg: PipelineConfig,
    seed: int,
    model_cfg: ModelConfig,
) -> ArmFold:
    """Arm L* on one fold: train outside the fold, score the fold in three views."""
    assert plan.leak_train is not None and plan.leak_test is not None
    x_tr, y_tr = marked.x.iloc[plan.leak_train], marked.y.iloc[plan.leak_train]
    x_te, y_te = marked.x.iloc[plan.leak_test], marked.y.iloc[plan.leak_test]
    src = marked.source_index[plan.leak_test]
    real_pos = np.flatnonzero(src >= 0).astype(np.int64)
    in_p = np.isin(src, plan.p_idx) & (src >= 0)
    views = {
        "all": np.arange(plan.leak_test.size, dtype=np.int64),
        "real": real_pos,
        "real_P": np.flatnonzero(in_p).astype(np.int64),
    }
    return _score_arm("L", x_tr, y_tr, x_te, y_te, views, models, cfg, seed, model_cfg)


# ---------------------------------------------------------------------------------------- log
def metrics_record(row: MetricsRow) -> dict[str, Any]:
    """The logged form of one metrics row: the seven reported metrics plus the confusion counts."""
    out: dict[str, Any] = {
        m: (balanced_accuracy(row) if m == "balanced_accuracy" else row.value(m))
        for m in REPORTED_METRICS
    }
    out["confusion"] = row.confusion.as_dict()
    out["notes"] = list(row.notes)
    return out


def _arm_dict(a: ArmFold) -> dict[str, Any]:
    return {
        "arm": a.arm,
        "n_train": a.n_train,
        "train_label_counts": a.train_label_counts,
        "view_counts": a.view_counts,
        "features": None
        if a.features is None
        else {
            "n_input": a.features.n_input,
            "pearson_dropped": list(a.features.pearson_dropped),
            "selected": list(a.features.selected),
            "mi_ranking": [[n, s] for n, s in a.features.mi_ranking],
        },
        "step_seconds": a.step_seconds,
        "models": [
            {
                "model": m.model,
                "status": "ok" if m.error is None else "NOT RUN",
                "error": m.error,
                "fit_seconds": m.fit_seconds,
                "predict_seconds": m.predict_seconds,
                "views": None
                if m.views is None
                else {v: metrics_record(r) for v, r in m.views.items()},
            }
            for m in a.models
        ],
    }


def unit_id(result: UnitResult) -> str:
    """``m6b_<dataset>_<variant>_seed<seed>_<first 16 hex of the config hash>``."""
    return f"m6b_{result.dataset}_{result.variant}_seed{result.seed}_{result.config_hash[:16]}"


def unit_log_payload(
    result: UnitResult, environment: dict[str, Any], git: dict[str, Any]
) -> dict[str, Any]:
    """The JSON-ready record of one unit."""
    not_run = {
        f"{a.arm}/{m.model}/fold{f.fold}": m.error
        for f in result.folds
        for a in f.arms
        for m in a.models
        if m.error is not None
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": unit_id(result),
        "design": DESIGN,
        "dataset": result.dataset,
        "variant": result.variant,
        "seed": result.seed,
        "config": result.config,
        "config_hash": result.config_hash,
        "environment": environment,
        "git": git,
        "seconds_total": result.seconds,
        "step_seconds": result.step_seconds,
        "stages": [asdict(s) for s in result.stages],
        "s2_columns": list(result.s2_columns),
        "resample": result.resample,
        "not_run": not_run,
        "folds": [
            {
                "fold": f.fold,
                "n_real_test": f.n_real_test,
                "real_test_counts": f.real_test_counts,
                "p_counts": f.p_counts,
                "leak": f.leak,
                "arms": [_arm_dict(a) for a in f.arms],
            }
            for f in result.folds
        ],
    }


def write_unit_log(
    result: UnitResult, directory: Path, environment: dict[str, Any], git: dict[str, Any]
) -> Path:
    """Write ``<directory>/<unit id>.json``; returns the path (the same unit overwrites itself)."""
    payload = unit_log_payload(result, environment, git)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{payload['run_id']}.json"
    path.write_text(json.dumps(payload, indent=1, sort_keys=True, allow_nan=False) + "\n", "utf-8")
    _log.info("wrote unit log %s", path)
    return path
