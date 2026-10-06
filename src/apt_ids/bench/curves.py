"""The curve run and its sanity gate (docs/DEVIATIONS.md DEV-34 items 7 and 8).

``run_curve_runs`` re-runs, for one dataset, exactly the two runs the brief names (``paper-s0``
and ``honest-U-s0`` fold 0 only) with fixed-grid ROC / PR curves switched on, and writes
``curves_*.json`` logs. No pipeline step and no hashed config value differs from the M5 run of
the same name. ``compare_logs`` is the gate: the new log against the earlier ``run_*`` log of the
same config hash, scalar by scalar.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from apt_ids.bench.harness import RunResult, run_honest_mode, run_paper_mode
from apt_ids.bench.runlog import git_info, write_curve_log
from apt_ids.bench.study import StudyConfig
from apt_ids.data.contract import LoadedDataset
from apt_ids.eval.metrics import CURVE_GRID_POINTS, METRIC_NAMES
from apt_ids.util.environment import environment_info
from apt_ids.util.logging import get_logger

_log = get_logger(__name__)

CURVE_RUNS: tuple[str, ...] = ("paper-s0", "honest-U-s0")
CROSS_PLATFORM_CEILING = 0.01  # DEV-34 item 8: absolute, any scalar metric
CROSS_PLATFORM_ROW_CEILING = 4  # DEV-34 item 8: n_train / n_test difference in rows
CONFUSION_KEYS = ("tp", "tn", "fp", "fn")


def curve_result(study: StudyConfig, ds: LoadedDataset, run: str, curve_points: int) -> RunResult:
    """One of :data:`CURVE_RUNS` with curves on; honest runs stop after fold 0."""
    if run not in CURVE_RUNS:
        raise KeyError(f"{run!r} is not a curve run; the brief fixes {list(CURVE_RUNS)}")
    if run == "paper-s0":
        return run_paper_mode(ds, study.pipeline, 0, curve_points=curve_points)
    return run_honest_mode(
        ds, study.pipeline, study.honest_seed, "U", curve_points=curve_points, max_folds=1
    )


def run_curve_runs(
    study: StudyConfig,
    ds: LoadedDataset,
    out_dir: Path,
    repo_root: Path,
    runs: Sequence[str] = CURVE_RUNS,
    curve_points: int = CURVE_GRID_POINTS,
) -> list[Path]:
    """Run ``runs`` and write one ``curves_*.json`` each; the git state is read once."""
    for run in runs:
        if run not in study.run_ids():
            raise KeyError(f"{run!r} is not a run of this study: {list(study.run_ids())}")
    env = environment_info()
    git = git_info(repo_root)
    paths: list[Path] = []
    for run in runs:
        _log.info("curve run %s starting", run)
        result = curve_result(study, ds, run, curve_points)
        max_folds = 1 if run.startswith("honest") else None
        paths.append(write_curve_log(result, out_dir, curve_points, max_folds, env, git))
    return paths


# ------------------------------------------------------------------------------ sanity gate
@dataclass(frozen=True)
class ScalarDiff:
    """One compared number: ``None`` on either side is a structural difference."""

    model: str
    name: str
    new: float | None
    old: float | None

    @property
    def abs_diff(self) -> float | None:
        if self.new is None or self.old is None:
            return 0.0 if self.new is None and self.old is None else None
        return abs(self.new - self.old)


def _is_count(d: ScalarDiff) -> bool:
    return d.name.startswith("confusion.")


@dataclass(frozen=True)
class Comparison:
    """New curve log versus its earlier ``run_*`` log (same config hash, same seed, fold 0)."""

    run_id: str
    source_run_id: str
    exact_required: bool
    config_hash_equal: bool
    diffs: tuple[ScalarDiff, ...]
    structure: Mapping[str, bool]  # n_train, n_test, label counts, selected features, status
    row_diff: int  # max |n_train - n_train'|, |n_test - n_test'|

    @property
    def max_abs(self) -> float:
        """Largest absolute difference of a metric (the ten of ``METRIC_NAMES``, not a count)."""
        vals = [d.abs_diff for d in self.diffs if d.abs_diff is not None and not _is_count(d)]
        return max(vals, default=0.0)

    @property
    def max_count_diff(self) -> float:
        """Largest absolute difference of a confusion count (reported; not gated cross-platform)."""
        vals = [d.abs_diff for d in self.diffs if d.abs_diff is not None and _is_count(d)]
        return max(vals, default=0.0)

    @property
    def mismatches(self) -> tuple[ScalarDiff, ...]:
        """Differences the gate counts: any at all when exact, above the ceiling otherwise."""
        out = []
        for d in self.diffs:
            a = d.abs_diff
            if a is None:
                out.append(d)
            elif self.exact_required:
                if a > 0.0:
                    out.append(d)
            elif not _is_count(d) and a > CROSS_PLATFORM_CEILING:
                out.append(d)  # DEV-34 Am. 2: the ceiling is for the ten metrics, not for counts
        return tuple(out)

    @property
    def passed(self) -> bool:
        if not self.config_hash_equal or self.mismatches:
            return False
        if self.exact_required:
            return all(self.structure.values()) and self.row_diff == 0
        return self.row_diff <= CROSS_PLATFORM_ROW_CEILING and self.structure["status"]


def _fold_of(log: Mapping[str, Any], fold: int | None) -> Mapping[str, Any]:
    for f in log["folds"]:
        if f["fold"] == fold:
            out: Mapping[str, Any] = f
            return out
    raise KeyError(f"fold {fold!r} not in log {log['run_id']}")


def _scalars(model: Mapping[str, Any]) -> dict[str, float | None]:
    m = model["metrics"]
    out: dict[str, float | None] = {k: m[k] for k in METRIC_NAMES}
    out.update({f"confusion.{k}": float(m["confusion"][k]) for k in CONFUSION_KEYS})
    return out


def compare_logs(
    new: Mapping[str, Any], old: Mapping[str, Any], *, exact_required: bool
) -> Comparison:
    """Compare the first fold of ``new`` with the same-numbered fold of ``old`` (DEV-34 item 8)."""
    fold_no = new["folds"][0]["fold"]
    fn = _fold_of(new, fold_no)
    fo = _fold_of(old, fold_no)
    old_models = {m["model"]: m for m in fo["models"]}
    diffs: list[ScalarDiff] = []
    status_ok = [m["model"] for m in fn["models"]] == [m["model"] for m in fo["models"]]
    for m in fn["models"]:
        o = old_models.get(m["model"])
        if o is None or (m["metrics"] is None) != (o["metrics"] is None):
            status_ok = False
            continue
        if m["metrics"] is None:
            continue
        sn, so = _scalars(m), _scalars(o)
        diffs.extend(ScalarDiff(m["model"], k, sn[k], so[k]) for k in sn)
    structure = {
        "n_train": fn["n_train"] == fo["n_train"],
        "n_test": fn["n_test"] == fo["n_test"],
        "train_label_counts": fn["train_label_counts"] == fo["train_label_counts"],
        "test_label_counts": fn["test_label_counts"] == fo["test_label_counts"],
        "selected": fn["features"]["selected"] == fo["features"]["selected"],
        # the M5 logs of NSL-KDD and UNSW-NB15 predate the MI ranking (DEV-31): nothing to compare
        "mi_ranking": "mi_ranking" not in fo["features"]
        or fn["features"]["mi_ranking"] == fo["features"]["mi_ranking"],
        "status": status_ok,
    }
    row_diff = max(abs(fn["n_train"] - fo["n_train"]), abs(fn["n_test"] - fo["n_test"]))
    return Comparison(
        new["run_id"],
        old["run_id"],
        exact_required,
        new["config_hash"] == old["config_hash"],
        tuple(diffs),
        structure,
        row_diff,
    )


def summary_row(dataset: str, cmp: Comparison) -> dict[str, object]:
    """One CSV row of the gate: counts, worst difference (and where) and the verdict."""
    worst = max(
        (d for d in cmp.diffs if d.abs_diff is not None and not _is_count(d)),
        key=lambda d: d.abs_diff or 0.0,
        default=None,
    )
    return {
        "dataset": dataset,
        "run_id": cmp.run_id,
        "source_run_id": cmp.source_run_id,
        "rule": "exact" if cmp.exact_required else f"<= {CROSS_PLATFORM_CEILING} cross-platform",
        "config_hash_equal": cmp.config_hash_equal,
        "n_compared": len(cmp.diffs),
        "n_nonzero": sum(1 for d in cmp.diffs if d.abs_diff != 0.0),
        "max_abs_diff": cmp.max_abs,
        "max_count_diff": cmp.max_count_diff,
        "worst": "" if worst is None else f"{worst.model}.{worst.name}",
        "row_diff": cmp.row_diff,
        **{f"same_{k}": v for k, v in cmp.structure.items()},
        "verdict": "PASS" if cmp.passed else "MISMATCH",
    }
