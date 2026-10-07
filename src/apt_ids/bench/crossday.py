"""The M9 cross-day generalization and repair study (docs/DEVIATIONS.md DEV-38).

One *unit* is one split (``X0`` random 70:30, ``X1`` Monday-Wednesday -> Thursday-Friday, ``X2``
Monday-Thursday -> Friday) and one model seed. The full cleaned CIC-IDS2017 frame is split, the
train rows are partitioned once into fit (80%) and validation (20%) rows, and every arm trains on
the fit rows only: Pearson > 0.90, mutual-information top 30 (estimated on a seeded 200,000-row
subsample of the fit rows) and the scaler are fitted on the fit rows; the validation rows feed
only the threshold arms (R2, R3); the test rows are scored and never used to fit or choose
anything. Arms: A0 ``hybrid_combo``, A1 ``hybrid_proba_avg``, R1 (A1 with class weights), R2 (A1
with a validation-selected threshold), R3 (R1 + R2), D1 (A1 without the port column), plus four
reference models. Nothing is tuned and a model that raises is NOT RUN with its reason.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

import numpy as np
import numpy.typing as npt
import pandas as pd
import yaml

from apt_ids.data import cic_ids2017
from apt_ids.data.contract import LoadedDataset
from apt_ids.eval.metrics import (
    COMBO_PROBA_NOTE,
    CurveRecord,
    MetricsRow,
    curve_grids,
    evaluate,
    per_group_recall,
    tpr_at_fpr,
)
from apt_ids.eval.thresholds import ThresholdSelection, select_threshold
from apt_ids.models.base import Classifier
from apt_ids.models.hybrid import HybridProbaAvg, make_weighted_base_models
from apt_ids.models.registry import REGISTRY, ModelConfig, create
from apt_ids.preprocess.features import MutualInfoSelector, PearsonFilter, Standardizer
from apt_ids.preprocess.rows import clean_rows
from apt_ids.split.cross_day import (
    DAY_SPLITS,
    day_split,
    days_of,
    stratified_partition,
    stratified_subsample,
)
from apt_ids.util.config import ConfigError, DatasetConfig
from apt_ids.util.logging import get_logger
from apt_ids.util.serialization import config_hash

_log = get_logger(__name__)

DESIGN = "m9-1"
SCHEMA_VERSION = 1
ARMS: tuple[str, ...] = ("A0", "A1", "R1", "R2", "R3", "D1")
SPLITS: tuple[str, ...] = ("X0", "X1", "X2")
BENIGN = "Benign"
IntArray = npt.NDArray[np.int64]
StrArray = npt.NDArray[np.str_]

# Arm -> (registry model it builds on or None for R1, feature set, source arm for a threshold arm).
_MODEL_OF_ARM: dict[str, str | None] = {
    "A0": "hybrid_combo",
    "A1": "hybrid_proba_avg",
    "D1": "hybrid_proba_avg",
}
_DERIVED: dict[str, str] = {"R2": "A1", "R3": "R1"}  # threshold arm -> the arm whose fit it reuses


# -------------------------------------------------------------------------------------- spec
@dataclass(frozen=True)
class CrossDaySpec:
    """``configs/m9_crossday.yaml``: the frozen design (DEV-38)."""

    design: str
    dataset_name: str
    raw_dir: Path
    seeds: tuple[int, ...]
    splits: tuple[str, ...]
    test_size: float
    val_fraction: float
    partition_seed: int
    corr_threshold: float
    mi_k: int
    mi_sample_size: int
    mi_sample_seed: int
    operating_threshold: float
    threshold_max_fpr: float
    tpr_fpr_targets: tuple[float, ...]
    port_column: str
    arms: tuple[str, ...]
    references: tuple[str, ...]

    def hashed(self) -> dict[str, Any]:
        """Everything that defines a result, minus the machine-specific data path."""
        return {
            "design": self.design,
            "dataset": self.dataset_name,
            "test_size": self.test_size,
            "val_fraction": self.val_fraction,
            "partition_seed": self.partition_seed,
            "corr_threshold": self.corr_threshold,
            "mi_k": self.mi_k,
            "mi_sample_size": self.mi_sample_size,
            "mi_sample_seed": self.mi_sample_seed,
            "operating_threshold": self.operating_threshold,
            "threshold_max_fpr": self.threshold_max_fpr,
            "tpr_fpr_targets": list(self.tpr_fpr_targets),
            "port_column": self.port_column,
            "arms": list(self.arms),
            "references": list(self.references),
        }


_KEYS = frozenset(
    {
        "design", "dataset", "seeds", "splits", "test_size", "val_fraction", "partition_seed",
        "corr_threshold", "mi_k", "mi_sample_size", "mi_sample_seed", "operating_threshold",
        "threshold_max_fpr", "tpr_fpr_targets", "port_column", "arms", "references",
    }
)  # fmt: skip


def _is_int(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_real(v: object) -> bool:
    return isinstance(v, int | float) and not isinstance(v, bool)


def _fraction(data: dict[str, Any], key: str) -> float:
    v = data[key]
    if not (_is_real(v) and 0.0 < v < 1.0):
        raise ConfigError(f"{key}: must be a number in (0, 1), got {v!r}")
    return float(v)


def _names(data: dict[str, Any], key: str, allowed: Sequence[str] | None = None) -> tuple[str, ...]:
    v = data[key]
    ok = (
        isinstance(v, list)
        and v
        and all(isinstance(x, str) and x for x in v)
        and len(set(v)) == len(v)
    )
    if not ok:
        raise ConfigError(f"{key}: must be a non-empty list of distinct names, got {v!r}")
    names = tuple(cast(list[str], v))
    if allowed is not None and set(names) - set(allowed):
        raise ConfigError(f"{key}: {sorted(set(names) - set(allowed))} not in {list(allowed)}")
    return names


def load_crossday_spec(path: Path, root: Path) -> CrossDaySpec:
    """Load and validate the M9 YAML; ``raw_dir`` is resolved against ``root`` if relative."""
    try:
        data = yaml.safe_load(path.read_text("utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ConfigError(f"{path}: cannot read: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: top level must be a mapping")
    unknown = sorted(set(data) - _KEYS)
    missing = sorted(_KEYS - set(data))
    if unknown or missing:
        raise ConfigError(f"{path}: unknown key(s) {unknown}, missing key(s) {missing}")
    ds = data["dataset"]
    if not (isinstance(ds, dict) and set(ds) == {"name", "raw_dir"}):
        raise ConfigError("dataset: must hold exactly name and raw_dir")
    if ds["name"] != "cic_ids2017":
        raise ConfigError(f"dataset.name: M9 runs on cic_ids2017 only, got {ds['name']!r}")
    seeds = data["seeds"]
    if not (isinstance(seeds, list) and seeds and all(_is_int(s) and s >= 0 for s in seeds)):
        raise ConfigError(f"seeds: must be a non-empty list of ints >= 0, got {seeds!r}")
    for key in ("partition_seed", "mi_sample_seed", "mi_k", "mi_sample_size"):
        if not (_is_int(data[key]) and data[key] >= 0):
            raise ConfigError(f"{key}: must be an int >= 0, got {data[key]!r}")
    if data["mi_k"] < 1 or data["mi_sample_size"] < 1:
        raise ConfigError("mi_k and mi_sample_size must be >= 1")
    targets = data["tpr_fpr_targets"]
    if not (
        isinstance(targets, list) and targets and all(_is_real(t) and 0 < t < 1 for t in targets)
    ):
        raise ConfigError(
            f"tpr_fpr_targets: must be a non-empty list of numbers in (0, 1), got {targets!r}"
        )
    port = data["port_column"]
    if not (isinstance(port, str) and port):
        raise ConfigError(f"port_column: must be a column name, got {port!r}")
    arms = _names(data, "arms", ARMS)
    for derived, source in _DERIVED.items():
        if derived in arms and source not in arms:
            raise ConfigError(f"arms: {derived} reuses the fit of {source}, which is not listed")
    refs = _names(data, "references", sorted(REGISTRY))
    raw = Path(ds["raw_dir"])
    return CrossDaySpec(
        design=str(data["design"]),
        dataset_name=str(ds["name"]),
        raw_dir=raw if raw.is_absolute() else root / raw,
        seeds=tuple(int(s) for s in seeds),
        splits=_names(data, "splits", SPLITS),
        test_size=_fraction(data, "test_size"),
        val_fraction=_fraction(data, "val_fraction"),
        partition_seed=int(data["partition_seed"]),
        corr_threshold=_fraction(data, "corr_threshold"),
        mi_k=int(data["mi_k"]),
        mi_sample_size=int(data["mi_sample_size"]),
        mi_sample_seed=int(data["mi_sample_seed"]),
        operating_threshold=_fraction(data, "operating_threshold"),
        threshold_max_fpr=_fraction(data, "threshold_max_fpr"),
        tpr_fpr_targets=tuple(float(t) for t in targets),
        port_column=port,
        arms=arms,
        references=refs,
    )


# -------------------------------------------------------------------------------------- frame
@dataclass(frozen=True)
class CrossDayFrame:
    """The cleaned frame in model-ready form: features, binary label, family, day (row-aligned)."""

    x: pd.DataFrame
    y: IntArray
    family: StrArray
    day: StrArray
    cleaning: dict[str, int]


def build_frame(ds: LoadedDataset) -> CrossDayFrame:
    """Stateless row filters (NaN/inf, then exact duplicates on features + label), then arrays.

    Implements DEV-38 item 1. The first occurrence of a duplicate in the loader's chronological
    file order is kept. The day comes from the ``source_file`` stem (``split.cross_day``).
    """
    features = ds.feature_columns()
    rows_in = len(ds.frame)
    cleaned = clean_rows(ds.frame, features, ds.label_column)
    frame = cleaned.frame
    stems = frame[cic_ids2017.SOURCE_FILE_COLUMN].astype(str).to_numpy(dtype=str)
    counts = {"rows_loaded": rows_in}
    counts.update({f"dropped_{r.name}": r.rows_dropped for r in cleaned.reports})
    counts["rows_cleaned"] = len(frame)
    return CrossDayFrame(
        x=frame[features].reset_index(drop=True),
        y=frame[ds.label_column].to_numpy(dtype=np.int64),
        family=frame[ds.category_column].astype(str).to_numpy(dtype=str),
        day=days_of(stems),
        cleaning=counts,
    )


def load_frame(spec: CrossDaySpec, raw_dir: Path | None = None) -> CrossDayFrame:
    """Load the eight day files (stage S0, never sampled) and clean them."""
    config = DatasetConfig(spec.dataset_name, (raw_dir or spec.raw_dir).resolve(), None)
    ds = cic_ids2017.load(config, 0)
    return build_frame(ds)


def frame_counts(cf: CrossDayFrame) -> dict[str, Any]:
    """Rows of the cleaned frame per day, per family and per (day, family): counts only."""
    by_day = pd.Series(cf.day).value_counts()
    by_family = pd.Series(cf.family).value_counts()
    both = pd.Series(np.char.add(np.char.add(cf.day, "|"), cf.family)).value_counts()
    return {
        "cleaning": cf.cleaning,
        "rows": int(cf.y.size),
        "positive_rows": int(cf.y.sum()),
        "per_day": {str(k): int(v) for k, v in by_day.sort_index().items()},
        "per_family": {str(k): int(v) for k, v in by_family.sort_index().items()},
        "per_day_family": {str(k): int(v) for k, v in both.sort_index().items()},
    }


# -------------------------------------------------------------------------------------- plan
@dataclass(frozen=True)
class UnitPlan:
    """Row positions of one unit: train = fit + validation, and test (all disjoint)."""

    split: str
    seed: int
    fit_idx: IntArray
    val_idx: IntArray
    test_idx: IntArray


def plan_unit(cf: CrossDayFrame, spec: CrossDaySpec, split: str, seed: int) -> UnitPlan:
    """The split and the fit / validation partition (DEV-38 item 3). Pure function of its inputs."""
    if split == "X0":
        train_idx, test_idx = stratified_partition(cf.family, spec.test_size, seed)
    elif split in DAY_SPLITS:
        train_idx, test_idx = day_split(cf.day, DAY_SPLITS[split])
    else:
        raise ValueError(f"unknown split {split!r}; known: {list(SPLITS)}")
    rest, sel = stratified_partition(cf.family[train_idx], spec.val_fraction, spec.partition_seed)
    return UnitPlan(split, seed, train_idx[rest], train_idx[sel], test_idx)


def _set_counts(cf: CrossDayFrame, idx: IntArray) -> dict[str, Any]:
    y = cf.y[idx]
    fam, cnt = np.unique(cf.family[idx], return_counts=True)
    return {
        "n": int(idx.size),
        "n_positive": int(y.sum()),
        "prevalence": float(y.mean()) if idx.size else None,
        "families": {str(f): int(c) for f, c in zip(fam, cnt, strict=True)},
    }


def plan_counts(cf: CrossDayFrame, plan: UnitPlan) -> dict[str, Any]:
    """Sizes, prevalences and per-family counts of the fit, validation and test rows."""
    return {
        "fit": _set_counts(cf, plan.fit_idx),
        "validation": _set_counts(cf, plan.val_idx),
        "test": _set_counts(cf, plan.test_idx),
    }


# -------------------------------------------------------------------------------------- features
@dataclass(frozen=True)
class FittedM9Features:
    """Pearson -> MI -> scaler fitted on the fit rows only (DEV-38 item 4)."""

    columns: tuple[str, ...]
    pearson: PearsonFilter
    mi: MutualInfoSelector
    scaler: Standardizer
    mi_rows: int
    seconds: dict[str, float]

    def transform(self, x: pd.DataFrame) -> pd.DataFrame:
        return self.scaler.transform(
            self.mi.transform(self.pearson.transform(x[list(self.columns)]))
        )

    def report(self) -> dict[str, Any]:
        assert self.mi.scores_ is not None
        return {
            "n_input": len(self.columns),
            "pearson_dropped": list(self.pearson.drop_columns_),
            "selected": list(self.mi.selected_columns_),
            "mi_ranking": [[n, float(self.mi.scores_[n])] for n in self.mi.ranking_],
            "mi_rows": self.mi_rows,
        }


def fit_m9_features(
    x_fit: pd.DataFrame,
    y_fit: IntArray,
    family_fit: StrArray,
    spec: CrossDaySpec,
    seed: int,
    columns: Sequence[str],
) -> FittedM9Features:
    """Fit the three feature steps on ``x_fit`` (the FIT rows) restricted to ``columns``.

    Implements paper §3.2 feature selection and standardisation without balancing (DEV-38 item 4).
    The Pearson filter and the scaler see every fit row; the MI estimate sees a stratified,
    seeded subsample of ``spec.mi_sample_size`` of them. The function receives no other rows.
    """
    seconds: dict[str, float] = {}
    cols = tuple(columns)
    xc = x_fit[list(cols)]
    t0 = time.perf_counter()
    pearson = PearsonFilter(spec.corr_threshold).fit(xc)
    xa = pearson.transform(xc)
    seconds["pearson"] = time.perf_counter() - t0
    t0 = time.perf_counter()
    sub = stratified_subsample(family_fit, spec.mi_sample_size, spec.mi_sample_seed)
    mi = MutualInfoSelector(spec.mi_k, seed).fit(xa.iloc[sub], pd.Series(y_fit[sub]))
    seconds["mutual_info"] = time.perf_counter() - t0
    t0 = time.perf_counter()
    scaler = Standardizer().fit(mi.transform(xa))
    seconds["scale"] = time.perf_counter() - t0
    return FittedM9Features(cols, pearson, mi, scaler, int(sub.size), seconds)


# -------------------------------------------------------------------------------------- arms
ModelBuilder = Callable[[str, int, int, int, int], Classifier]


def default_build(
    kind: str, seed: int, n_jobs: int, n_negative: int, n_positive: int
) -> Classifier:
    """``kind`` is an arm name (``A0``, ``A1``, ``D1``, ``R1``) or a registry model name."""
    if kind == "R1":
        return HybridProbaAvg(
            seed,
            n_jobs,
            base_models=make_weighted_base_models(seed, n_negative, n_positive, n_jobs),
        )
    model = _MODEL_OF_ARM.get(kind, kind)
    assert model is not None
    return create(model, ModelConfig(n_jobs=n_jobs), seed)


@dataclass
class ArmRun:
    """One arm on one unit: metrics at the operating point, threshold-free TPRs, families."""

    arm: str
    model: str
    feature_set: str
    operating_threshold: float | str
    metrics: MetricsRow | None = None
    tpr_at_fpr: dict[str, float | None] = field(default_factory=dict)
    families: list[dict[str, Any]] = field(default_factory=list)
    curves: CurveRecord | None = None
    threshold: ThresholdSelection | None = None
    fit_seconds: float = 0.0
    predict_seconds: float = 0.0
    notes: tuple[str, ...] = ()
    error: str | None = None


@dataclass
class _Scored:
    pred: IntArray
    score: npt.NDArray[np.float64]
    score_val: npt.NDArray[np.float64] | None
    fit_seconds: float
    predict_seconds: float


def _fit_and_score(
    model: Classifier,
    xf: pd.DataFrame,
    yf: IntArray,
    xv: pd.DataFrame | None,
    xt: pd.DataFrame,
) -> _Scored:
    t0 = time.perf_counter()
    model.fit(xf, yf)
    t1 = time.perf_counter()
    pred = np.asarray(model.predict(xt), dtype=np.int64)
    score = np.asarray(model.predict_proba(xt)[:, 1], dtype=np.float64)
    score_val = None if xv is None else np.asarray(model.predict_proba(xv)[:, 1], dtype=np.float64)
    return _Scored(pred, score, score_val, t1 - t0, time.perf_counter() - t1)


def _score_arm(
    run: ArmRun,
    scored: _Scored,
    pred: IntArray,
    y_test: IntArray,
    family_test: StrArray,
    fit_families: dict[str, int],
    spec: CrossDaySpec,
) -> ArmRun:
    run.metrics = evaluate(y_test, pred, scored.score, run.notes)
    run.tpr_at_fpr = {f"{t:g}": tpr_at_fpr(y_test, scored.score, t) for t in spec.tpr_fpr_targets}
    run.curves = curve_grids(y_test, scored.score, run.metrics)
    run.families = [
        {
            "family": g.group,
            "n": g.n,
            "detected": g.detected,
            "recall": g.recall,
            "n_fit": fit_families.get(g.group, 0),
            "seen": fit_families.get(g.group, 0) > 0,
        }
        for g in per_group_recall(family_test, y_test, pred)
    ]
    run.fit_seconds = scored.fit_seconds
    run.predict_seconds = scored.predict_seconds
    return run


def _failed(arm: str, model: str, fset: str, op: float | str, exc: Exception) -> ArmRun:
    msg = f"{type(exc).__name__}: {exc}"
    _log.error("arm %s (%s) NOT RUN: %s", arm, model, msg)
    return ArmRun(arm, model, fset, op, error=msg)


# -------------------------------------------------------------------------------------- unit
@dataclass
class UnitResult:
    """Everything a unit log records."""

    split: str
    seed: int
    config: dict[str, Any]
    config_hash: str
    cleaning: dict[str, int]
    counts: dict[str, Any]
    features: dict[str, dict[str, Any]]
    arms: list[ArmRun]
    seconds: dict[str, float]
    n_jobs: int | None


def unit_config(spec: CrossDaySpec, split: str, seed: int) -> dict[str, Any]:
    """The hashed configuration of one unit (no path, no ``n_jobs``: DEV-38 item 9)."""
    return {"spec": spec.hashed(), "split": split, "seed": seed}


def unit_id(split: str, seed: int, digest: str) -> str:
    return f"m9_{split}_seed{seed}_{digest[:16]}"


def expected_unit_hash(spec: CrossDaySpec, split: str, seed: int) -> str:
    return config_hash(unit_config(spec, split, seed))


def run_unit(
    cf: CrossDayFrame,
    spec: CrossDaySpec,
    split: str,
    seed: int,
    *,
    n_jobs: int = 1,
    build: ModelBuilder = default_build,
    counts_only: bool = False,
) -> UnitResult:
    """Run (or, with ``counts_only``, only plan) one unit. Implements DEV-38 items 3-7."""
    t_unit = time.perf_counter()
    plan = plan_unit(cf, spec, split, seed)
    config = unit_config(spec, split, seed)
    counts = plan_counts(cf, plan)
    result = UnitResult(
        split, seed, config, config_hash(config), cf.cleaning, counts, {}, [], {}, n_jobs
    )
    for name in ("fit", "validation", "test"):
        _log.info(
            "%s s%d %s: %s",
            split,
            seed,
            name,
            {k: v for k, v in counts[name].items() if k != "families"},
        )
    if counts_only:
        return result

    y_fit = cf.y[plan.fit_idx]
    y_val = cf.y[plan.val_idx]
    y_test = cf.y[plan.test_idx]
    fam_test = cf.family[plan.test_idx]
    fit_families: dict[str, int] = counts["fit"]["families"]
    n_neg = int((y_fit == 0).sum())
    n_pos = int((y_fit == 1).sum())
    all_cols = list(cf.x.columns)
    if spec.port_column not in all_cols:
        raise ConfigError(f"port_column {spec.port_column!r} is not a feature column")
    sets = {"full": all_cols, "noport": [c for c in all_cols if c != spec.port_column]}
    wants_val = {"A1": "R2" in spec.arms, "R1": "R3" in spec.arms}

    # (arm or reference, feature set); a derived arm reuses its source's fit.
    jobs: list[tuple[str, str]] = [(arm, "full") for arm in ("A0", "A1", "R1") if arm in spec.arms]
    jobs += [(ref, "full") for ref in spec.references]
    if "D1" in spec.arms:
        jobs.append(("D1", "noport"))

    scored: dict[str, _Scored] = {}
    runs: dict[str, ArmRun] = {}
    for fset in ("full", "noport"):
        todo = [(k, f) for k, f in jobs if f == fset]
        if not todo:
            continue
        t0 = time.perf_counter()
        raw_fit = cf.x.iloc[plan.fit_idx]
        feats = fit_m9_features(raw_fit, y_fit, cf.family[plan.fit_idx], spec, seed, sets[fset])
        xf = feats.transform(raw_fit)
        del raw_fit
        xv = feats.transform(cf.x.iloc[plan.val_idx])
        xt = feats.transform(cf.x.iloc[plan.test_idx])
        result.features[fset] = feats.report()
        result.seconds[f"features_{fset}"] = time.perf_counter() - t0
        _log.info(
            "%s s%d features %s: %d selected", split, seed, fset, len(feats.mi.selected_columns_)
        )
        for kind, _ in todo:
            model_name = _MODEL_OF_ARM.get(kind, kind) or "hybrid_proba_avg"
            op: float | str = (
                spec.operating_threshold if kind in ("A1", "R1", "D1") else "model.predict"
            )
            notes = (COMBO_PROBA_NOTE,) if kind == "A0" else ()
            t0 = time.perf_counter()
            try:
                model = build(kind, seed, n_jobs, n_neg, n_pos)
                s = _fit_and_score(model, xf, y_fit, xv if wants_val.get(kind, False) else None, xt)
            except Exception as exc:  # noqa: BLE001 - recorded as NOT RUN, never swallowed
                runs[kind] = _failed(kind, model_name, fset, op, exc)
                continue
            scored[kind] = s
            run = ArmRun(kind, model_name, fset, op, notes=notes)
            runs[kind] = _score_arm(run, s, s.pred, y_test, fam_test, fit_families, spec)
            _log.info("%s s%d %s done in %.1fs", split, seed, kind, time.perf_counter() - t0)
        del xf, xv, xt

    for derived, source in _DERIVED.items():
        if derived not in spec.arms:
            continue
        src = scored.get(source)
        if src is None or src.score_val is None:
            runs[derived] = ArmRun(derived, "hybrid_proba_avg", "full", "validation-selected",
                                   error=f"source arm {source} was not scored")  # fmt: skip
            continue
        sel = select_threshold(y_val, src.score_val, spec.threshold_max_fpr)
        pred = (src.score >= sel.threshold).astype(np.int64)
        run = ArmRun(derived, "hybrid_proba_avg", "full", sel.threshold, threshold=sel)
        runs[derived] = _score_arm(run, src, pred, y_test, fam_test, fit_families, spec)
        run.fit_seconds = 0.0  # no second fit: the source arm's model, a different threshold
        run.predict_seconds = 0.0

    order = [*spec.arms, *spec.references]
    for key in order:
        if key in runs:
            result.arms.append(runs[key])
    result.seconds["unit"] = time.perf_counter() - t_unit
    return result


# -------------------------------------------------------------------------------------- log
def _arm_dict(a: ArmRun) -> dict[str, Any]:
    return {
        "arm": a.arm,
        "model": a.model,
        "feature_set": a.feature_set,
        "status": "ok" if a.error is None else "NOT RUN",
        "error": a.error,
        "operating_threshold": a.operating_threshold,
        "threshold_selection": None if a.threshold is None else a.threshold.as_dict(),
        "metrics": None if a.metrics is None else a.metrics.as_dict(),
        "tpr_at_fpr": a.tpr_at_fpr,
        "families": a.families,
        "curves": None if a.curves is None else a.curves.as_dict(),
        "fit_seconds": a.fit_seconds,
        "predict_seconds": a.predict_seconds,
        "notes": list(a.notes),
    }


def unit_log_payload(
    result: UnitResult, environment: dict[str, Any], git: dict[str, Any]
) -> dict[str, Any]:
    """The JSON-ready record of one unit."""
    env = dict(environment)
    env["n_jobs"] = result.n_jobs
    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": unit_id(result.split, result.seed, result.config_hash),
        "design": DESIGN,
        "dataset": "cic_ids2017",
        "split": result.split,
        "seed": result.seed,
        "config": result.config,
        "config_hash": result.config_hash,
        "environment": env,
        "git": git,
        "cleaning": result.cleaning,
        "counts": result.counts,
        "features": result.features,
        "not_run": {a.arm: a.error for a in result.arms if a.error is not None},
        "seconds": result.seconds,
        "arms": [_arm_dict(a) for a in result.arms],
    }


def write_unit_log(
    result: UnitResult, directory: Path, environment: dict[str, Any], git: dict[str, Any]
) -> Path:
    """Write ``<directory>/<unit id>.json`` and return its path (a rerun overwrites itself)."""
    payload = unit_log_payload(result, environment, git)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{payload['run_id']}.json"
    path.write_text(json.dumps(payload, indent=1, sort_keys=True, allow_nan=False) + "\n", "utf-8")
    _log.info("wrote unit log %s", path)
    return path
