"""The run-log writer: one JSON per run under ``results/logs/`` (docs/EXPERIMENTS.md, DEV-29).

A log holds the config and its hash, the seed, the library versions (``environment_info()``), the
git commit (and whether the tree was dirty), the timings, the per-class counts at every stage and
every model's metrics per fold with the mean/std summary. ``RESULTS.md`` rows cite a log by its
``run_id`` (the file stem). Undefined metrics are ``null``, never NaN.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import asdict
from pathlib import Path
from typing import Any

from apt_ids.bench.harness import FoldResult, ModelOutcome, RunResult
from apt_ids.util.environment import environment_info
from apt_ids.util.logging import get_logger

_log = get_logger(__name__)

SCHEMA_VERSION = 1


def git_info(root: Path) -> dict[str, Any]:
    """HEAD commit and a dirty flag for the repo at ``root``; ``None`` fields if git is unusable."""

    def run(*args: str) -> str | None:
        try:
            out = subprocess.run(
                ["git", "--no-optional-locks", *args],
                cwd=root,
                capture_output=True,
                text=True,
                check=True,
                timeout=30,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        return out.stdout.strip()

    status = run("status", "--porcelain")
    return {
        "commit": run("rev-parse", "HEAD"),
        "branch": run("rev-parse", "--abbrev-ref", "HEAD"),
        "dirty": None if status is None else bool(status),
    }


def _outcome_dict(o: ModelOutcome) -> dict[str, Any]:
    out: dict[str, Any] = {
        "model": o.model,
        "status": "ok" if o.error is None else "NOT RUN",
        "error": o.error,
        "fit_seconds": o.fit_seconds,
        "predict_seconds": o.predict_seconds,
        "metrics": None if o.metrics is None else o.metrics.as_dict(),
    }
    if o.curves is not None:  # only a curve run (DEV-34) has this key: M5 logs are unchanged
        out["curves"] = o.curves.as_dict()
    return out


def _fold_dict(f: FoldResult) -> dict[str, Any]:
    return {
        "fold": f.fold,
        "n_train": f.n_train,
        "n_test": f.n_test,
        "train_label_counts": f.train_label_counts,
        "test_label_counts": f.test_label_counts,
        "balance": None if f.balance is None else asdict(f.balance),
        "features": {
            "n_input": f.features.n_input,
            "pearson_dropped": list(f.features.pearson_dropped),
            "selected": list(f.features.selected),
            "mi_ranking": [[name, score] for name, score in f.features.mi_ranking],
        },
        "step_seconds": f.step_seconds,
        "models": [_outcome_dict(o) for o in f.models],
    }


def run_id(result: RunResult) -> str:
    """``run_<dataset>_<mode>_<arm>_seed<seed>_<first 16 hex of the config hash>``."""
    return (
        f"run_{result.dataset}_{result.mode}_{result.arm}_seed{result.seed}_"
        f"{result.config_hash[:16]}"
    )


def run_log_payload(
    result: RunResult,
    environment: dict[str, Any] | None = None,
    git: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The JSON-ready run record (``environment`` / ``git`` default to the live ones)."""
    summary = {
        model: {metric: s.as_dict() for metric, s in metrics.items()}
        for model, metrics in result.summary().items()
    }
    one_hot = {col: list(names) for col, names in result.one_hot.items()}
    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id(result),
        "dataset": result.dataset,
        "mode": result.mode,
        "arm": result.arm,
        "seed": result.seed,
        "config": result.config,
        "config_hash": result.config_hash,
        "environment": environment_info() if environment is None else environment,
        "git": git if git is not None else {"commit": None, "branch": None, "dirty": None},
        "seconds_total": result.seconds,
        "step_seconds": result.step_seconds,
        "stages": [asdict(s) for s in result.stages],
        "not_run": result.not_run(),
        "folds": [_fold_dict(f) for f in result.folds],
        "summary": summary,
        **({"one_hot": one_hot} if one_hot else {}),
    }


def write_run_log(
    result: RunResult,
    directory: Path,
    environment: dict[str, Any] | None = None,
    git: dict[str, Any] | None = None,
) -> Path:
    """Write ``<directory>/<run_id>.json`` and return its path (overwrites the same run id)."""
    payload = run_log_payload(result, environment, git)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{payload['run_id']}.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n", "utf-8")
    _log.info("wrote run log %s", path)
    return path


def curve_run_id(result: RunResult) -> str:
    """``curves_<dataset>_<mode>_<arm>_seed<seed>_<first 16 hex of the config hash>``."""
    return run_id(result).replace("run_", "curves_", 1)


def curve_log_payload(
    result: RunResult,
    curve_points: int,
    max_folds: int | None,
    environment: dict[str, Any] | None = None,
    git: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The record of a curve run (DEV-34): the ``run_*`` layout plus the curve fields.

    ``source_run_id`` names the earlier ``run_*`` log of the same config hash that the sanity gate
    compares with; ``kind`` is ``"curves"``.
    """
    payload = run_log_payload(result, environment, git)
    payload["source_run_id"] = payload["run_id"]
    payload["run_id"] = curve_run_id(result)
    payload["kind"] = "curves"
    payload["curve_points"] = curve_points
    payload["max_folds"] = max_folds
    return payload


def write_curve_log(
    result: RunResult,
    directory: Path,
    curve_points: int,
    max_folds: int | None,
    environment: dict[str, Any] | None = None,
    git: dict[str, Any] | None = None,
) -> Path:
    """Write ``<directory>/curves_<...>.json`` (never a ``run_*`` file) and return its path."""
    payload = curve_log_payload(result, curve_points, max_folds, environment, git)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{payload['run_id']}.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n", "utf-8")
    _log.info("wrote curve log %s", path)
    return path
