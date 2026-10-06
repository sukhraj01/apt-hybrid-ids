"""The two run orders, ``paper_mode`` and ``honest_mode`` (docs/DEVIATIONS.md DEV-29).

Implements the pipeline of paper Fig. 1 end to end for one dataset (docs/ARCHITECTURE.md D4):

* ``paper_mode`` (leaks by design, DEV-01): S0 -> per-file stratified sample -> stateless row
  filters -> one-hot -> SMOTETomek on the FULL data -> one unstratified 70:30 split -> Pearson
  filter, mutual-information top-k and scaler fitted on the TRAIN split -> every model -> metrics
  on the test split.
* ``honest_mode`` (DEV-13, DEV-25): the same S0 -> sample -> row filters -> one-hot, then stratified
  k-fold on the UNBALANCED rows; per fold the Pearson filter, MI selector and scaler are fitted on
  the TRAIN fold only; arm ``U`` does not balance, arm ``B`` applies SMOTETomek to the TRAIN fold
  only. The test fold is only transformed, never resampled.

This module is the only place the order lives: every helper it calls (``data``, ``preprocess``,
``balance``, ``split``, ``models``, ``eval``) is mode-free. A model that raises is recorded as
NOT RUN with the reason (never dropped, never retried). Nothing is written to disk here
(``bench/runlog.py`` does that).
"""

from __future__ import annotations

import time
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

import pandas as pd

from apt_ids.balance.smote_tomek import BalanceReport, smote_tomek
from apt_ids.bench.streaming import PresampledDataset
from apt_ids.data.contract import LoadedDataset
from apt_ids.data.sampling import Rounding, stratified_sample
from apt_ids.eval.metrics import (
    COMBO_PROBA_NOTE,
    CurveRecord,
    MetricsRow,
    MetricSummary,
    summarize,
)
from apt_ids.eval.run_classifier import run_classifier
from apt_ids.models.registry import REGISTRY, ModelConfig, create
from apt_ids.preprocess.features import (
    MutualInfoSelector,
    OneHotEncoder,
    PearsonFilter,
    Standardizer,
)
from apt_ids.preprocess.rows import clean_rows, restrict_rows
from apt_ids.split.splitters import honest_mode_folds, paper_mode_split
from apt_ids.util.config import ConfigError, Mode
from apt_ids.util.logging import get_logger
from apt_ids.util.serialization import config_hash

_log = get_logger(__name__)

SOURCE_FILE_COLUMN = "source_file"  # the loaders' file-provenance metadata column

Arm = Literal["paper", "U", "B"]

# Flags that belong on a model's metrics row (DEV-29, decision 1).
MODEL_NOTES: dict[str, tuple[str, ...]] = {"hybrid_combo": (COMBO_PROBA_NOTE,)}


@dataclass(frozen=True)
class PipelineConfig:
    """Every number the run orders use; hashed into the run's config hash (DEV-29).

    ``within_column`` is the loader's file-provenance column the sampler works within (NSL-KDD:
    ``source_file``, DEV-16); ``None`` samples over the whole frame. ``sample_frac`` ``None`` means
    no sampling step at all (UNSW-NB15, DEV-30). ``keep_source_files`` / ``keep_categories``
    restrict S0 to those ``source_file`` / category values before sampling (DEV-30); ``None`` keeps
    everything and is left out of the hashed config (``run_config_dict``), so a config without
    them hashes as it did before they existed. ``one_hot_columns`` names feature columns that are
    one-hot encoded although numeric (CSE-CIC-IDS2018's ``Protocol``, DEV-32); each must be a
    feature column of the dataset, and ``None`` is likewise left out of the hash.
    ``model_names`` is the ordered list of registry names to run.
    """

    dataset: str
    sample_frac: float | None
    model_names: tuple[str, ...]
    within_column: str | None = "source_file"
    rounding: Rounding = "half_up"
    corr_threshold: float = 0.90
    mi_k: int = 30
    test_size: float = 0.3
    n_folds: int = 5
    n_jobs: int = 1
    keep_source_files: tuple[str, ...] | None = None
    keep_categories: tuple[str, ...] | None = None
    one_hot_columns: tuple[str, ...] | None = None


# PipelineConfig fields that exist only when set; absent from the hashed config otherwise (DEV-30).
_OPTIONAL_HASHED = ("keep_source_files", "keep_categories", "one_hot_columns")


@dataclass(frozen=True)
class StageCount:
    """Row counts at one pipeline stage (docs/ARCHITECTURE.md D5): total, binary label, category."""

    stage: str
    n: int
    label_counts: dict[str, int]
    category_counts: dict[str, int] | None = None


@dataclass(frozen=True)
class FeatureReport:
    """What the fitted feature steps learned on the train rows of one fold.

    ``mi_ranking`` is every Pearson-kept column with its mutual-information score, best first
    (DEV-31); empty only for a report built without one.
    """

    n_input: int
    pearson_dropped: tuple[str, ...]
    selected: tuple[str, ...]
    mi_ranking: tuple[tuple[str, float], ...] = ()


@dataclass(frozen=True)
class ModelOutcome:
    """One model on one test set: its metrics and times, or NOT RUN with the reason."""

    model: str
    metrics: MetricsRow | None
    fit_seconds: float
    predict_seconds: float
    error: str | None = None
    curves: CurveRecord | None = None


@dataclass(frozen=True)
class FoldResult:
    """One evaluated split: ``fold`` is ``None`` for the single ``paper_mode`` split."""

    fold: int | None
    n_train: int
    n_test: int
    train_label_counts: dict[str, int]
    test_label_counts: dict[str, int]
    balance: BalanceReport | None
    features: FeatureReport
    step_seconds: dict[str, float]
    models: tuple[ModelOutcome, ...]


@dataclass(frozen=True)
class RunResult:
    """One run (``paper`` seed, or one ``honest`` arm): everything a run log records."""

    mode: Mode
    arm: Arm
    seed: int
    dataset: str
    config: dict[str, Any]
    config_hash: str
    stages: tuple[StageCount, ...]
    folds: tuple[FoldResult, ...]
    seconds: float
    step_seconds: dict[str, float] = field(default_factory=dict)
    one_hot: dict[str, tuple[str, ...]] = field(default_factory=dict)

    def summary(self) -> dict[str, dict[str, MetricSummary]]:
        """Per model, mean/std of every metric over this run's folds (one fold: std is ``None``)."""
        return summarize_models([o for f in self.folds for o in f.models])

    def not_run(self) -> dict[str, str]:
        """Model -> reason, for every model that failed in at least one fold."""
        return {o.model: o.error for f in self.folds for o in f.models if o.error is not None}


def summarize_models(outcomes: Sequence[ModelOutcome]) -> dict[str, dict[str, MetricSummary]]:
    """Per-model metric summaries over the outcomes that have metrics (NOT RUN ones are skipped)."""
    by_model: dict[str, list[MetricsRow]] = {}
    for o in outcomes:
        if o.metrics is not None:
            by_model.setdefault(o.model, []).append(o.metrics)
    return {m: summarize(rows) for m, rows in by_model.items()}


@dataclass(frozen=True)
class PreparedData:
    """S2 in model-ready form: the one-hot, all-numeric feature matrix, labels, and stage counts."""

    x: pd.DataFrame
    y: pd.Series
    stages: tuple[StageCount, ...]
    step_seconds: dict[str, float]
    one_hot: dict[str, tuple[str, ...]] = field(default_factory=dict)


# ----------------------------------------------------------------------------------- helpers
def _label_counts(y: pd.Series) -> dict[str, int]:
    vc = y.value_counts().sort_index()
    return {str(k): int(v) for k, v in vc.items()}


def _stage(name: str, frame: pd.DataFrame, ds: LoadedDataset) -> StageCount:
    cat = frame[ds.category_column].value_counts().sort_index()
    return StageCount(
        name,
        len(frame),
        _label_counts(frame[ds.label_column]),
        {str(k): int(v) for k, v in cat.items()},
    )


def forbidden_columns(ds: LoadedDataset) -> tuple[str, ...]:
    """Metadata, label, raw label and category column names: never a model input (DEV-29)."""
    names = [*ds.metadata_columns, ds.label_column, ds.category_column]
    if ds.raw_label_column is not None:
        names.append(ds.raw_label_column)
    return tuple(dict.fromkeys(names))


def run_config_dict(
    cfg: PipelineConfig, mode: Mode, arm: Arm, seed: int, model_cfg: ModelConfig
) -> dict[str, Any]:
    """The hashed configuration of one run (no machine-specific path)."""
    pipeline = asdict(cfg)
    for key in _OPTIONAL_HASHED:
        if pipeline[key] is None:
            del pipeline[key]
    return {
        "pipeline": pipeline,
        "mode": mode,
        "arm": arm,
        "seed": seed,
        "model_config": asdict(model_cfg),
    }


def _model_config(ds: LoadedDataset, cfg: PipelineConfig) -> ModelConfig:
    return ModelConfig(n_jobs=cfg.n_jobs, forbidden_columns=forbidden_columns(ds))


def prepare_s2(ds: LoadedDataset, cfg: PipelineConfig, seed: int) -> PreparedData:
    """S0 -> [restrict] -> sample (S1) -> stateless row filters (S2) -> one-hot.

    Mode-free, label-free fitting. Implements paper Fig. 1 "Data Sampling" / "Data Cleaning"
    stages and the Fig. 8 one-hot encoding. The one-hot vocabulary is taken from the cleaned frame
    (DEV-29, decision 3). A ``keep_*`` restriction adds the stage ``S0_restricted``; with
    ``sample_frac`` ``None`` there is no sampling and ``S1`` equals its input (DEV-30). A
    :class:`PresampledDataset` (CSE-CIC-IDS2018, DEV-32) brings S1 for this seed already drawn by
    the streaming sampler and its S0 counts from the stream; nothing before S1 is recomputed.
    Numeric columns named in ``cfg.one_hot_columns`` are encoded too and must be feature columns.
    """
    seconds: dict[str, float] = {}
    features = ds.feature_columns()
    named = cfg.one_hot_columns or ()
    absent = [c for c in named if c not in features]
    if absent:
        raise ConfigError(f"one_hot_columns: {absent} are not feature columns of {cfg.dataset!r}")
    if isinstance(ds, PresampledDataset):
        if cfg.keep_source_files is not None or cfg.keep_categories is not None:
            raise ConfigError("a presampled (streamed) dataset cannot be restricted by keep_*")
        if cfg.sample_frac is None:
            raise ConfigError("a presampled (streamed) dataset needs sample_frac")
        ds.require_sampling(cfg.sample_frac, cfg.within_column, cfg.rounding)
        stages = [StageCount("S0", ds.s0_rows, ds.s0_label_counts, ds.s0_category_counts)]
        frame = ds.s1_for(seed)
        seconds["sample"] = ds.sample_seconds
    else:
        stages = [_stage("S0", ds.frame, ds)]
        frame = ds.frame
        if cfg.keep_source_files is not None:
            frame = restrict_rows(frame, SOURCE_FILE_COLUMN, cfg.keep_source_files).frame
        if cfg.keep_categories is not None:
            frame = restrict_rows(frame, ds.category_column, cfg.keep_categories).frame
        if frame is not ds.frame:
            stages.append(_stage("S0_restricted", frame, ds))
        t0 = time.perf_counter()
        if cfg.sample_frac is not None:
            frame = stratified_sample(
                frame,
                ds.category_column,
                cfg.sample_frac,
                seed,
                within=cfg.within_column,
                rounding=cfg.rounding,
            ).frame
        seconds["sample"] = time.perf_counter() - t0
    stages.append(_stage("S1", frame, ds))

    t0 = time.perf_counter()
    cleaned = clean_rows(frame, features, ds.label_column)
    seconds["clean"] = time.perf_counter() - t0
    frame = cleaned.frame
    stages.append(_stage("S2", frame, ds))

    categorical = [c for c in features if c in named or not pd.api.types.is_numeric_dtype(frame[c])]
    t0 = time.perf_counter()
    encoder = OneHotEncoder(categorical).fit(frame[features])
    encoded = encoder.transform(frame[features])
    seconds["one_hot"] = time.perf_counter() - t0
    x = encoded.astype("float64")
    y = frame[ds.label_column].astype("int64")
    one_hot = {c: tuple(names) for c, names in encoder.encoded_names_.items() if c in named}
    return PreparedData(x, y, tuple(stages), seconds, one_hot)


@dataclass(frozen=True)
class FittedFeatureSteps:
    """The Pearson -> mutual-information -> scaler chain fitted on one set of train rows.

    ``transform`` applies the chain, unchanged, to any other rows; ``report`` and ``seconds`` are
    what a run log records about the fit (``seconds`` has the keys ``pearson``, ``mutual_info`` and
    ``scale``).
    """

    pearson: PearsonFilter
    mi: MutualInfoSelector
    scaler: Standardizer
    report: FeatureReport
    seconds: dict[str, float]

    def transform(self, x: pd.DataFrame) -> pd.DataFrame:
        return self.scaler.transform(self.mi.transform(self.pearson.transform(x)))


def fit_feature_steps(
    x_train: pd.DataFrame, y_train: pd.Series, cfg: PipelineConfig, seed: int
) -> tuple[FittedFeatureSteps, pd.DataFrame]:
    """Fit Pearson -> MI -> scaler on the TRAIN rows only; return the steps and the train matrix.

    Mode-free: it is handed the finished train rows and cannot tell which mode (or which M6b arm)
    made them. Implements paper §3.2 feature selection and standardisation (DEV-17).
    """
    seconds: dict[str, float] = {}
    n_input = x_train.shape[1]

    t0 = time.perf_counter()
    pearson = PearsonFilter(cfg.corr_threshold).fit(x_train)
    xa_train = pearson.transform(x_train)
    seconds["pearson"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    mi = MutualInfoSelector(cfg.mi_k, seed).fit(xa_train, y_train)
    xb_train = mi.transform(xa_train)
    seconds["mutual_info"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    scaler = Standardizer().fit(xb_train)
    x_tr = scaler.transform(xb_train)
    seconds["scale"] = time.perf_counter() - t0

    assert mi.scores_ is not None  # fitted above
    ranking = tuple((name, float(mi.scores_[name])) for name in mi.ranking_)
    report = FeatureReport(n_input, pearson.drop_columns_, mi.selected_columns_, ranking)
    return FittedFeatureSteps(pearson, mi, scaler, report, seconds), x_tr


def _fit_features_and_score(
    x_train: pd.DataFrame,
    y_train: pd.Series,
    x_test: pd.DataFrame,
    y_test: pd.Series,
    cfg: PipelineConfig,
    seed: int,
    model_cfg: ModelConfig,
    curve_points: int | None = None,
) -> tuple[FeatureReport, dict[str, float], tuple[ModelOutcome, ...]]:
    """Fit the feature steps on the TRAIN rows only, transform both sides, run every model.

    Mode-free: it is handed the finished train and test rows and cannot tell which mode made them.
    Implements paper §3.2 feature selection and standardisation (DEV-17) and Fig. 1 classifiers.
    """
    steps, x_tr = fit_feature_steps(x_train, y_train, cfg, seed)
    x_te = steps.transform(x_test)
    outcomes: list[ModelOutcome] = []
    for name in cfg.model_names:
        outcomes.append(
            _run_model(name, model_cfg, seed, x_tr, y_train, x_te, y_test, curve_points)
        )
    return steps.report, steps.seconds, tuple(outcomes)


def _run_model(
    name: str,
    model_cfg: ModelConfig,
    seed: int,
    x_train: pd.DataFrame,
    y_train: pd.Series,
    x_test: pd.DataFrame,
    y_test: pd.Series,
    curve_points: int | None = None,
) -> ModelOutcome:
    """Run one model; a failure becomes a NOT RUN outcome with the reason (DEV-29, decision 7)."""
    t0 = time.perf_counter()
    try:
        clf = create(name, model_cfg, seed)
        run = run_classifier(
            clf, x_train, y_train, x_test, y_test, MODEL_NOTES.get(name, ()), curve_points
        )
    except Exception as exc:  # noqa: BLE001 - recorded as NOT RUN, never swallowed
        msg = f"{type(exc).__name__}: {exc}"
        _log.error("model %s NOT RUN: %s", name, msg)
        return ModelOutcome(name, None, time.perf_counter() - t0, 0.0, msg)
    _log.info(
        "model %s: f1=%s fit %.1fs predict %.1fs",
        name,
        run.metrics.f1,
        run.fit_seconds,
        run.predict_seconds,
    )
    return ModelOutcome(name, run.metrics, run.fit_seconds, run.predict_seconds, None, run.curves)


def _check_models(cfg: PipelineConfig) -> None:
    unknown = [m for m in cfg.model_names if m not in REGISTRY]
    if unknown:
        raise KeyError(f"unknown model(s) {unknown}; registered: {sorted(REGISTRY)}")


def _fold_result(
    fold: int | None,
    x_train: pd.DataFrame,
    y_train: pd.Series,
    x_test: pd.DataFrame,
    y_test: pd.Series,
    balance: BalanceReport | None,
    cfg: PipelineConfig,
    seed: int,
    model_cfg: ModelConfig,
    curve_points: int | None = None,
) -> FoldResult:
    report, seconds, outcomes = _fit_features_and_score(
        x_train, y_train, x_test, y_test, cfg, seed, model_cfg, curve_points
    )
    return FoldResult(
        fold,
        len(y_train),
        len(y_test),
        _label_counts(y_train),
        _label_counts(y_test),
        balance,
        report,
        seconds,
        outcomes,
    )


# ------------------------------------------------------------------------------- run orders
def run_paper_mode(
    ds: LoadedDataset, cfg: PipelineConfig, seed: int, *, curve_points: int | None = None
) -> RunResult:
    """``paper_mode``: balance FIRST (leaks by design), then split, then fit on the train split.

    Implements the paper's Fig. 1 order (DEV-01, DEV-17, DEV-24). ``curve_points`` only adds the
    fixed-grid curves of each model's scores to its outcome (DEV-34); no step and no hashed config
    value depends on it.
    """
    _check_models(cfg)
    model_cfg = _model_config(ds, cfg)
    t_start = time.perf_counter()
    prep = prepare_s2(ds, cfg, seed)
    seconds = dict(prep.step_seconds)

    t0 = time.perf_counter()
    x_bal, y_bal, balance = smote_tomek(prep.x, prep.y, seed)  # FULL data, before the split
    seconds["smote_tomek"] = time.perf_counter() - t0
    s3 = StageCount("S3", len(y_bal), _label_counts(y_bal))

    t0 = time.perf_counter()
    split = paper_mode_split(y_bal.to_numpy(), seed, cfg.test_size)
    seconds["split"] = time.perf_counter() - t0
    x_train, y_train = x_bal.iloc[split.train_idx], y_bal.iloc[split.train_idx]
    x_test, y_test = x_bal.iloc[split.test_idx], y_bal.iloc[split.test_idx]
    s4 = (
        StageCount("S4_train", len(y_train), _label_counts(y_train)),
        StageCount("S4_test", len(y_test), _label_counts(y_test)),
    )

    fold = _fold_result(
        None, x_train, y_train, x_test, y_test, balance, cfg, seed, model_cfg, curve_points
    )
    stages = (*prep.stages, s3, *s4)
    config = run_config_dict(cfg, "paper", "paper", seed, model_cfg)
    return RunResult(
        "paper",
        "paper",
        seed,
        cfg.dataset,
        config,
        config_hash(config),
        stages,
        (fold,),
        time.perf_counter() - t_start,
        seconds,
        prep.one_hot,
    )


def run_honest_mode(
    ds: LoadedDataset,
    cfg: PipelineConfig,
    seed: int,
    arm: Literal["U", "B"],
    *,
    curve_points: int | None = None,
    max_folds: int | None = None,
) -> RunResult:
    """``honest_mode``: split FIRST on the unbalanced rows; per fold fit everything on train only.

    Arm ``U`` does not balance; arm ``B`` applies SMOTETomek to the train fold only. The test
    fold is never resampled (DEV-01, DEV-13, DEV-25). ``max_folds`` stops after the first folds
    and ``curve_points`` adds the fixed-grid curves (DEV-34); neither is part of the hashed config
    and neither changes any evaluated fold.
    """
    _check_models(cfg)
    model_cfg = _model_config(ds, cfg)
    t_start = time.perf_counter()
    prep = prepare_s2(ds, cfg, seed)
    seconds = dict(prep.step_seconds)

    folds: list[FoldResult] = []
    for split in honest_mode_folds(prep.y.to_numpy(), seed, cfg.n_folds):
        if max_folds is not None and len(folds) >= max_folds:
            break
        x_train, y_train = prep.x.iloc[split.train_idx], prep.y.iloc[split.train_idx]
        x_test, y_test = prep.x.iloc[split.test_idx], prep.y.iloc[split.test_idx]
        balance: BalanceReport | None = None
        if arm == "B":
            t0 = time.perf_counter()
            x_train, y_train, balance = smote_tomek(x_train, y_train, seed)  # train fold only
            seconds["smote_tomek"] = seconds.get("smote_tomek", 0.0) + time.perf_counter() - t0
        _log.info("honest %s fold %s: train %d test %d", arm, split.fold, len(y_train), len(y_test))
        folds.append(
            _fold_result(
                split.fold,
                x_train,
                y_train,
                x_test,
                y_test,
                balance,
                cfg,
                seed,
                model_cfg,
                curve_points,
            )
        )
    config = run_config_dict(cfg, "honest", arm, seed, model_cfg)
    return RunResult(
        "honest",
        arm,
        seed,
        cfg.dataset,
        config,
        config_hash(config),
        prep.stages,
        tuple(folds),
        time.perf_counter() - t_start,
        seconds,
        prep.one_hot,
    )


__all__ = [
    "Arm",
    "FeatureReport",
    "FittedFeatureSteps",
    "FoldResult",
    "ModelOutcome",
    "PipelineConfig",
    "PreparedData",
    "RunResult",
    "StageCount",
    "fit_feature_steps",
    "forbidden_columns",
    "prepare_s2",
    "run_config_dict",
    "run_honest_mode",
    "run_paper_mode",
    "summarize_models",
]
