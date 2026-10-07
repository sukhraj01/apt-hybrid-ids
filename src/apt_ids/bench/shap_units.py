"""SHAP units: re-train two tree models through the frozen pipeline, gate them, explain them.

Implements paper §5.2 (SHAP, Figs 25-26) under docs/DEVIATIONS.md DEV-36. One *unit run* is one
(dataset, mode) pair of one study: ``paper-s0`` (``paper_mode`` seed 0, the test split) or
``honest-U-s0`` (``honest_mode`` arm U, fold seed 0, fold 0 only). Its matrices are built from the
same mode-free pieces the harness uses (``prepare_s2``, ``smote_tomek``, the splitters,
``fit_feature_steps``) in the harness's order, the way ``bench/ablation.py`` does; the sanity gate
(re-trained metrics against the committed ``run_*`` log, exact) is what guards that restatement.
``random_forest`` and ``xgboost`` are then explained on a fixed seeded subsample of the test rows,
each in its native output space. Nothing is written here (``shap_cli.py`` writes the log), nothing
plots, and no per-row value leaves the process: the log holds per-feature aggregates only.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from apt_ids.balance.smote_tomek import smote_tomek
from apt_ids.bench.harness import (
    Arm,
    FittedFeatureSteps,
    PipelineConfig,
    fit_feature_steps,
    forbidden_columns,
    prepare_s2,
    run_config_dict,
)
from apt_ids.bench.runlog import SCHEMA_VERSION
from apt_ids.bench.study import StudyConfig
from apt_ids.data.contract import LoadedDataset
from apt_ids.eval.metrics import METRIC_NAMES
from apt_ids.eval.run_classifier import run_classifier
from apt_ids.features.ranking import (
    SWARM_BINS,
    bin_column,
    compare_rankings,
    feature_rank,
    mean_abs,
    rank_features,
    subsample_indices,
    top_k,
    value_percentiles,
)
from apt_ids.features.shap_importance import (
    ADDITIVITY_TOLERANCE,
    HYBRID_NOTE,
    SPACE_LABELS,
    additive,
    explain_tree,
    native_output,
    output_space,
)
from apt_ids.models.base import EstimatorClassifier
from apt_ids.models.registry import ModelConfig, create
from apt_ids.split.splitters import honest_mode_folds, paper_mode_split
from apt_ids.util.config import Mode
from apt_ids.util.logging import get_logger
from apt_ids.util.serialization import config_hash

_log = get_logger(__name__)

SHAP_MODELS: tuple[str, ...] = ("random_forest", "xgboost")
SHAP_RUNS: tuple[str, ...] = ("paper-s0", "honest-U-s0")  # DEV-36: the two units of a dataset
SAMPLE_SIZE = 2000
TOP_K_LOG = 10  # the top-10 list of DEV-36
TOP_K_SWARM = 15  # features drawn in the figures
# The model-matrix port-number columns (DEV-08); the other two datasets have none.
PORT_COLUMNS: dict[str, str] = {"cic_ids2017": "Destination Port", "cse_cic_ids2018": "Dst Port"}
CONFUSION_KEYS = ("tp", "tn", "fp", "fn")
KIND = "shap_unit"


@dataclass(frozen=True)
class UnitMatrices:
    """The finished matrices of one unit: scaled selected features, labels, and the fitted steps."""

    x_train: pd.DataFrame
    y_train: pd.Series
    x_test: pd.DataFrame
    y_test: pd.Series
    steps: FittedFeatureSteps
    mode: Mode
    arm: Arm
    seed: int
    fold: int | None


def parse_run(study: StudyConfig, run: str) -> tuple[Mode, Arm, int]:
    """(mode, arm, seed) of ``paper-s<k>`` or ``honest-U-s<k>`` (the only honest unit is arm U)."""
    if run not in SHAP_RUNS or run not in study.run_ids():
        raise KeyError(f"{run!r} is not a SHAP unit run; DEV-36 fixes {list(SHAP_RUNS)}")
    if run.startswith("paper-s"):
        return "paper", "paper", int(run.removeprefix("paper-s"))
    return "honest", "U", study.honest_seed


def build_unit_matrices(
    ds: LoadedDataset, cfg: PipelineConfig, mode: Mode, seed: int
) -> UnitMatrices:
    """Train / test matrices of the unit in the harness's order (DEV-36).

    ``paper``: S2 -> SMOTETomek on the full data -> one 70:30 split. ``honest`` arm U: S2 -> the
    first stratified fold (no balancing). The feature steps are fitted on the train rows only.
    """
    prep = prepare_s2(ds, cfg, seed)
    fold: int | None
    if mode == "paper":
        x_bal, y_bal, _ = smote_tomek(prep.x, prep.y, seed)
        split = paper_mode_split(y_bal.to_numpy(), seed, cfg.test_size)
        x, y = x_bal, y_bal
        fold = None
    elif mode == "honest":
        split = next(iter(honest_mode_folds(prep.y.to_numpy(), seed, cfg.n_folds)))
        x, y = prep.x, prep.y
        fold = split.fold
    else:
        raise KeyError(f"unknown mode {mode!r}")
    x_train, y_train = x.iloc[split.train_idx], y.iloc[split.train_idx]
    x_test, y_test = x.iloc[split.test_idx], y.iloc[split.test_idx]
    steps, x_tr = fit_feature_steps(x_train, y_train, cfg, seed)
    x_te = steps.transform(x_test)
    arm: Arm = "paper" if mode == "paper" else "U"
    return UnitMatrices(x_tr, y_train, x_te, y_test, steps, mode, arm, seed, fold)


# ---------------------------------------------------------------------------------------- gate
def find_source_log(
    logs_dir: Path, dataset: str, mode: str, arm: str, seed: int, chash: str
) -> Path | None:
    """The committed ``run_*`` log of this exact config hash (file-name suffix), or ``None``."""
    path = logs_dir / f"run_{dataset}_{mode}_{arm}_seed{seed}_{chash[:16]}.json"
    return path if path.is_file() else None


def _logged_fold(log: Mapping[str, Any], fold: int | None) -> Mapping[str, Any]:
    for f in log["folds"]:
        if f["fold"] == fold:
            out: Mapping[str, Any] = f
            return out
    raise KeyError(f"fold {fold!r} not in log {log['run_id']}")


def gate_unit(
    um: UnitMatrices,
    metrics: Mapping[str, Mapping[str, Any]],
    source: Mapping[str, Any] | None,
    chash: str,
) -> dict[str, Any]:
    """Exact comparison of the re-trained models with the committed log (DEV-36).

    ``metrics`` maps a model to its ``MetricsRow.as_dict()``. Compared: the ten metrics and the
    confusion counts of each model, the train / test sizes and label counts, the selected features
    and, when the log holds one, the MI ranking. ``passed`` is true only if every difference is 0
    and every structural field is equal; a missing source log is a failed gate, never a pass.
    """
    if source is None:
        return {"passed": False, "reason": "no committed run log with this config hash"}
    fold = _logged_fold(source, um.fold)
    logged = {m["model"]: m for m in fold["models"]}
    diffs: list[dict[str, Any]] = []
    for model, row in metrics.items():
        entry = logged.get(model)
        if entry is None or entry["metrics"] is None:
            diffs.append({"model": model, "name": "<model in log>", "new": None, "old": None})
            continue
        old = entry["metrics"]
        pairs = [(m, row[m], old[m]) for m in METRIC_NAMES]
        pairs += [
            (f"confusion.{k}", row["confusion"][k], old["confusion"][k]) for k in CONFUSION_KEYS
        ]
        for name, new_v, old_v in pairs:
            if new_v != old_v:
                diffs.append({"model": model, "name": name, "new": new_v, "old": old_v})
    mi_new = [[n, s] for n, s in um.steps.report.mi_ranking]
    structure = {
        "config_hash": source["config_hash"] == chash,
        "n_train": fold["n_train"] == len(um.y_train),
        "n_test": fold["n_test"] == len(um.y_test),
        "train_label_counts": fold["train_label_counts"] == _counts(um.y_train),
        "test_label_counts": fold["test_label_counts"] == _counts(um.y_test),
        "selected": fold["features"]["selected"] == list(um.steps.report.selected),
        # DEV-31: the logs of some units predate the MI ranking: nothing to compare then
        "mi_ranking": (not fold["features"].get("mi_ranking"))
        or fold["features"]["mi_ranking"] == mi_new,
    }
    return {
        "passed": not diffs and all(structure.values()),
        "reason": "",
        "n_compared": sum(len(METRIC_NAMES) + len(CONFUSION_KEYS) for _ in metrics),
        "n_differences": len(diffs),
        "differences": diffs,
        "structure": structure,
        "mi_ranking_in_log": bool(fold["features"].get("mi_ranking")),
    }


def _counts(y: pd.Series) -> dict[str, int]:
    vc = y.value_counts().sort_index()
    return {str(k): int(v) for k, v in vc.items()}


# ---------------------------------------------------------------------------------- the unit run
def _model_entry(
    name: str,
    clf: EstimatorClassifier,
    x_sample: pd.DataFrame,
    mi_scores: Mapping[str, float],
    mi_order: Sequence[str],
    dataset: str,
) -> dict[str, Any]:
    """Explain one fitted model on the sample and reduce it to per-feature aggregates."""
    space = output_space(name)
    names = [str(c) for c in x_sample.columns]
    arr = x_sample.to_numpy(dtype=np.float64)
    t0 = time.perf_counter()
    expl = explain_tree(clf.estimator, arr, names, space)
    seconds = time.perf_counter() - t0
    err, ok = additive(expl, native_output(clf.estimator, arr, space))
    scores = mean_abs(expl.values)
    ranking = rank_features(names, [float(s) for s in scores])
    port = PORT_COLUMNS.get(dataset)
    port_entry = feature_rank(ranking, port)
    agreement = compare_rankings({r.name: r.score for r in ranking}, mi_scores)
    pct = {n: value_percentiles(arr[:, i]) for i, n in enumerate(names)}
    col = {n: i for i, n in enumerate(names)}
    swarm: dict[str, Any] = {}
    for feat in top_k(ranking, TOP_K_SWARM):
        b = bin_column(expl.values[:, col[feat]], pct[feat], SWARM_BINS)
        swarm[feat] = {
            "edges": list(b.edges),
            "counts": list(b.counts),
            "mean_pct": list(b.mean_pct),
        }
    return {
        "model": name,
        "output_space": space,
        "output_space_label": SPACE_LABELS[space],
        "expected_value": expl.expected_value,
        "n_explained": int(arr.shape[0]),
        "n_features": len(names),
        "explain_seconds": seconds,
        "additivity": {
            "max_abs_error": err,
            "tolerance": ADDITIVITY_TOLERANCE[space],
            "within_tolerance": ok,
        },
        "mean_abs_shap": {r.name: r.score for r in ranking},  # best first
        "ranking": [r.name for r in ranking],
        "top10": list(top_k(ranking, TOP_K_LOG)),
        "port": {
            "column": port,
            "in_model_matrix": port_entry is not None,
            "rank": None if port_entry is None else port_entry.rank,
            "mean_abs_shap": None if port_entry is None else port_entry.score,
            "mi_rank_of_all_pearson_kept": (mi_order.index(port) + 1)
            if port is not None and port in mi_order
            else None,
        },
        "shap_vs_mi": {"n": agreement.n, "spearman": agreement.spearman},
        "swarm": swarm,
    }


def _gate_text(gate: Mapping[str, Any]) -> str:
    if gate["passed"]:
        return "PASS"
    if gate["reason"]:
        return f"FAIL ({gate['reason']})"
    bad = [k for k, v in gate["structure"].items() if not v]
    n_bad, n_all = gate["n_differences"], gate["n_compared"]
    return f"FAIL ({n_bad} of {n_all} values differ; structure differs: {bad})"


def indices_digest(idx: np.ndarray[Any, np.dtype[np.int64]]) -> str:
    """SHA-256 of the explained rows' positions (shows two models explained the same rows)."""
    return hashlib.sha256(np.ascontiguousarray(idx, dtype="<i8").tobytes()).hexdigest()


def run_shap_unit(
    study: StudyConfig,
    ds: LoadedDataset,
    run: str,
    logs_dir: Path,
    model_names: Sequence[str] = SHAP_MODELS,
    sample_size: int = SAMPLE_SIZE,
) -> dict[str, Any]:
    """Re-train, gate and explain one unit; return the JSON-ready log payload (no env / git)."""
    cfg = study.pipeline
    mode, arm, seed = parse_run(study, run)
    t_start = time.perf_counter()
    model_cfg = ModelConfig(n_jobs=cfg.n_jobs, forbidden_columns=forbidden_columns(ds))
    config = run_config_dict(cfg, mode, arm, seed, model_cfg)
    chash = config_hash(config)
    um = build_unit_matrices(ds, cfg, mode, seed)
    metrics: dict[str, dict[str, Any]] = {}
    fitted: dict[str, EstimatorClassifier] = {}
    for name in model_names:
        clf = create(name, model_cfg, seed)
        assert isinstance(clf, EstimatorClassifier)  # the two tree models are plain estimators
        r = run_classifier(clf, um.x_train, um.y_train, um.x_test, um.y_test)
        metrics[name] = r.metrics.as_dict()
        fitted[name] = clf
        _log.info("unit %s model %s re-trained: f1=%s", run, name, r.metrics.f1)
    source_path = find_source_log(logs_dir, cfg.dataset, mode, arm, seed, chash)
    source = None if source_path is None else json.loads(source_path.read_text("utf-8"))
    gate = gate_unit(um, metrics, source, chash)
    _log.info(
        "unit %s gate: %s", run, "PASS" if gate["passed"] else f"FAIL {gate.get('reason', '')}"
    )

    idx = subsample_indices(len(um.y_test), sample_size, seed)
    x_sample = um.x_test.iloc[idx]
    mi_scores = {n: s for n, s in um.steps.report.mi_ranking}
    mi_order = [n for n, _ in um.steps.report.mi_ranking]
    selected = list(um.steps.report.selected)
    models = [
        {
            **_model_entry(
                name,
                fitted[name],
                x_sample,
                {n: mi_scores[n] for n in selected if n in mi_scores},
                mi_order,
                cfg.dataset,
            ),
            "metrics": metrics[name],
        }
        for name in model_names
    ]
    n_test = len(um.y_test)
    pos = int((um.y_test == 1).sum())
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": KIND,
        "run_id": "",  # filled by the writer from the config hash
        "unit": run,
        "dataset": cfg.dataset,
        "mode": mode,
        "arm": arm,
        "seed": seed,
        "fold": um.fold,
        "config": config,
        "config_hash": chash,
        "source_run": {
            "run_id": None if source is None else source["run_id"],
            "sha256": None
            if source_path is None
            else hashlib.sha256(source_path.read_bytes()).hexdigest(),
        },
        "gate": gate,
        "split": {
            "n_train": len(um.y_train),
            "n_test": n_test,
            "train_label_counts": _counts(um.y_train),
            "test_label_counts": _counts(um.y_test),
            "test_attack_share": pos / n_test,
        },
        "features": {
            "selected": selected,
            "mi_scores": {n: mi_scores[n] for n in selected if n in mi_scores},
            "port_like_columns": [c for c in selected if "port" in c.lower()],
        },
        "sample": {
            "size": int(len(idx)),
            "seed": seed,
            "n_test": n_test,
            "indices_sha256": indices_digest(idx),
            "rule": "numpy.random.default_rng(seed).choice(n_test, size, replace=False), sorted",
        },
        "hybrid_note": HYBRID_NOTE,
        "models": models,
        "seconds_total": time.perf_counter() - t_start,
    }
