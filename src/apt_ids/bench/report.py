"""Turn run logs into ``RESULTS.md`` lines and the gap summary (docs/DEVIATIONS.md DEV-29).

Reads the JSON written by ``bench/runlog.py``; never recomputes a metric from raw predictions.
Means and standard deviations over seeds or folds come from ``eval.metrics.summarize_values``
(sample std, ddof 1). ``paper_reported`` numbers are parsed from ``RESULTS.md`` itself (Table 9 for
NSL-KDD), so the paper's values have exactly one source in the repo. Pure functions: nothing here
touches the data or writes a file.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from apt_ids.eval.metrics import METRIC_NAMES, PAPER_AUC_LABEL, MetricSummary, summarize_values

GROUPS: tuple[str, ...] = ("paper", "honest-U", "honest-B")
GROUP_TITLES = {
    "paper": "paper_mode",
    "honest-U": "honest_mode arm U (no balancing)",
    "honest-B": "honest_mode arm B (SMOTETomek on the train fold)",
}
# Short names used in RESULTS.md lines (the paper_reported rows use these).
SHORT = {
    "accuracy": "acc",
    "precision": "prec",
    "recall": "rec",
    "specificity": "tnr",
    "f1": "f1",
    "fpr": "fpr",
    "fnr": "fnr",
    "paper_auc": "paper_auc",
    "roc_auc": "roc_auc",
    "pr_auc": "pr_auc",
}
PAPER_NAME = {"hybrid_combo": "hybrid-rf-xgb"}
DL_MODELS = frozenset({"cnn", "ann", "mlp"})


def load_logs(directory: Path, dataset: str) -> list[dict[str, Any]]:
    """Every ``run_<dataset>_*.json`` in ``directory``, sorted by run id."""
    out = [
        json.loads(p.read_text("utf-8")) for p in sorted(directory.glob(f"run_{dataset}_*.json"))
    ]
    return [log for log in out if log["dataset"] == dataset]


def group_of(log: dict[str, Any]) -> str:
    """``paper`` for a ``paper_mode`` log, ``honest-U`` / ``honest-B`` for the two arms."""
    return "paper" if log["mode"] == "paper" else f"honest-{log['arm']}"


def group_logs(logs: Sequence[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Logs by group, each list ordered by seed."""
    out: dict[str, list[dict[str, Any]]] = {g: [] for g in GROUPS}
    for log in sorted(logs, key=lambda x: x["seed"]):
        out[group_of(log)].append(log)
    return out


def model_names(logs: Sequence[dict[str, Any]]) -> list[str]:
    """Model names in the order the first log lists them."""
    names: list[str] = []
    for log in logs:
        for fold in log["folds"]:
            for m in fold["models"]:
                if m["model"] not in names:
                    names.append(m["model"])
    return names


def _outcomes(logs: Sequence[dict[str, Any]], model: str) -> list[dict[str, Any]]:
    return [
        m for log in logs for fold in log["folds"] for m in fold["models"] if m["model"] == model
    ]


def metric_summary(logs: Sequence[dict[str, Any]], model: str, metric: str) -> MetricSummary:
    """Mean/std of ``metric`` for ``model`` over every fold of every log in ``logs``."""
    values: list[float | None] = [
        m["metrics"][metric] for m in _outcomes(logs, model) if m["metrics"] is not None
    ]
    return summarize_values(values)


def not_run(logs: Sequence[dict[str, Any]], model: str) -> list[str]:
    """Reasons ``model`` failed in any fold of ``logs`` (empty if it always ran)."""
    return sorted({m["error"] for m in _outcomes(logs, model) if m["error"] is not None})


def n_runs(logs: Sequence[dict[str, Any]], model: str) -> tuple[int, int]:
    """(folds that produced metrics, folds attempted) for ``model``."""
    outs = _outcomes(logs, model)
    return sum(1 for m in outs if m["metrics"] is not None), len(outs)


def mean_seconds(
    logs: Sequence[dict[str, Any]], model: str, key: str = "fit_seconds"
) -> float | None:
    vals = [m[key] for m in _outcomes(logs, model) if m["metrics"] is not None]
    return sum(vals) / len(vals) if vals else None


def fmt(s: MetricSummary, digits: int = 4) -> str:
    """``0.9876±0.0012`` (``±n/a`` for a single value, ``n/a`` when undefined)."""
    if s.mean is None:
        return "n/a"
    std = "n/a" if s.std is None else f"{s.std:.{digits}f}"
    return f"{s.mean:.{digits}f}±{std}"


_ROW = re.compile(
    r"^\S+ \| detection/(?P<ds>\S+) \| (?P<model>\S+)\s+\| (?P<body>.*?) \| paper_reported \|"
)


def paper_reported(results_md: Path, dataset_slug: str) -> dict[str, dict[str, float]]:
    """The ``paper_reported`` metric rows of one dataset in ``RESULTS.md``, by model name."""
    out: dict[str, dict[str, float]] = {}
    for line in results_md.read_text("utf-8").splitlines():
        m = _ROW.match(line)
        if m is None or m["ds"] != dataset_slug or "prose" in m["model"]:
            continue
        out[m["model"]] = {k: float(v) for k, v in re.findall(r"(\w+)=([0-9.]+)", m["body"])}
    return out


def results_lines(logs: Sequence[dict[str, Any]], dataset_slug: str, date: str) -> list[str]:
    """One ``measured`` line per (group, model): metrics as mean±std, run ids joined by ``+``."""
    lines: list[str] = []
    for group, glogs in group_logs(logs).items():
        if not glogs:
            continue
        ids = "+".join(log["run_id"] for log in glogs)
        unit = "seeds" if group == "paper" else "folds"
        for model in model_names(glogs):
            ok, tried = n_runs(glogs, model)
            cfg = f"{model} {GROUP_TITLES[group]} ({unit} n={tried})"
            if ok == 0:
                reasons = "; ".join(not_run(glogs, model))
                lines.append(
                    f"{date} | detection/{dataset_slug} | {cfg} | NOT RUN | measured | {ids} "
                    f"| {reasons}"
                )
                continue
            body = " ".join(
                f"{SHORT[m]}={fmt(metric_summary(glogs, model, m))}" for m in METRIC_NAMES
            )
            fit = mean_seconds(glogs, model)
            notes = [f"fit_s={fit:.1f}" if fit is not None else "fit_s=n/a"]
            if ok < tried:
                notes.append(
                    f"converged {ok}/{tried} {unit}; NOT RUN in {tried - ok}: "
                    + "; ".join(not_run(glogs, model))
                )
            if model in DL_MODELS:
                notes.append("F2: our own DL measurement, not the paper's identical rows")
            if model == "hybrid_combo":
                notes.append("roc/pr from combo predict_proba (F1/DEV-28)")
            lines.append(
                f"{date} | detection/{dataset_slug} | {cfg} | {body} | measured | {ids} "
                f"| {'; '.join(notes)}"
            )
    return lines


def gap_rows(
    logs: Sequence[dict[str, Any]], reported: dict[str, dict[str, float]]
) -> list[dict[str, Any]]:
    """Per model: paper_mode vs paper_reported F1, and honest minus paper_mode (the inflation)."""
    groups = group_logs(logs)
    rows: list[dict[str, Any]] = []
    for model in model_names([lg for g in groups.values() for lg in g]):
        row: dict[str, Any] = {"model": model, "counts": {}}
        for g in GROUPS:
            row["counts"][g] = n_runs(groups[g], model) if groups[g] else None
            row[g] = (
                {m: metric_summary(groups[g], model, m) for m in METRIC_NAMES}
                if groups[g]
                else None
            )
        rep = reported.get(PAPER_NAME.get(model, model.replace("_", "-")))
        row["paper_reported_f1"] = None if rep is None else rep.get("f1")
        rows.append(row)
    return rows


def _mean(row: dict[str, Any], group: str, metric: str) -> float | None:
    cell = row[group]
    return None if cell is None else cell[metric].mean


def _cell(row: dict[str, Any], group: str, metric: str) -> str:
    """``mean±std`` over the folds that produced metrics, suffixed ``(k/n)`` when some did not."""
    c = row[group]
    if c is None or c[metric].mean is None:
        return "NOT RUN"
    ok, tried = row["counts"][group]
    return fmt(c[metric]) + ("" if ok == tried else f" ({ok}/{tried} folds)")


def _delta(a: float | None, b: float | None) -> str:
    return "n/a" if a is None or b is None else f"{a - b:+.4f}"


def gap_table_markdown(rows: Sequence[dict[str, Any]]) -> str:
    """The session-file gap summary: F1 gaps, with AUC columns kept apart (never one column)."""
    head = (
        f"| model | paper_mode F1 (measured) | paper_reported F1 | paper_mode - reported "
        f"| honest U F1 | U - paper_mode | honest B F1 | B - paper_mode "
        f"| {PAPER_AUC_LABEL} paper_mode | roc_auc U | pr_auc U | roc_auc B | pr_auc B |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|"
    )
    out = [head]
    for r in rows:
        rep = r["paper_reported_f1"]
        paper_f1 = _mean(r, "paper", "f1")

        def cell(g: str, m: str, row: dict[str, Any] = r) -> str:
            return _cell(row, g, m)

        out.append(
            f"| {r['model']} | {cell('paper', 'f1')} | {'n/a' if rep is None else f'{rep:.4f}'} "
            f"| {_delta(paper_f1, rep)} | {cell('honest-U', 'f1')} "
            f"| {_delta(_mean(r, 'honest-U', 'f1'), paper_f1)} | {cell('honest-B', 'f1')} "
            f"| {_delta(_mean(r, 'honest-B', 'f1'), paper_f1)} | {cell('paper', 'paper_auc')} "
            f"| {cell('honest-U', 'roc_auc')} | {cell('honest-U', 'pr_auc')} "
            f"| {cell('honest-B', 'roc_auc')} | {cell('honest-B', 'pr_auc')} |"
        )
    return "\n".join(out)


class DirtyLogError(ValueError):
    """A run log was made from a dirty (or unknown) git tree and may not enter ``RESULTS.md``."""


def require_clean_logs(logs: Sequence[dict[str, Any]]) -> None:
    """Raise :class:`DirtyLogError` unless every log has ``git.dirty`` exactly ``False``."""
    bad = [log["run_id"] for log in logs if log.get("git", {}).get("dirty") is not False]
    if bad:
        raise DirtyLogError(f"run logs not made from a clean git tree: {bad}")


def attack_share_of_test_sets(logs: Sequence[dict[str, Any]]) -> float | None:
    """Attack share (label 1) of the test rows of ``logs``, pooled over every fold of every log."""
    pos = tot = 0
    for log in logs:
        for fold in log["folds"]:
            counts = fold["test_label_counts"]
            pos += counts.get("1", 0)
            tot += sum(counts.values())
    return pos / tot if tot else None


def wall_seconds(logs: Sequence[dict[str, Any]]) -> dict[str, float]:
    """Total wall seconds of each log, by run id (``seconds_total``)."""
    return {log["run_id"]: float(log["seconds_total"]) for log in logs}


def brief_table_markdown(rows: Sequence[dict[str, Any]]) -> str:
    """The REPORT table: paper_mode F1/roc_auc, arm U and arm B F1/roc_auc/pr_auc, paper F1."""
    head = (
        "| model | paper_mode F1 | paper_mode roc_auc | U F1 | U roc_auc | U pr_auc "
        "| B F1 | B roc_auc | B pr_auc | paper_reported F1 |\n"
        "|---|---|---|---|---|---|---|---|---|---|"
    )
    out = [head]
    for r in rows:

        def cell(g: str, m: str, row: dict[str, Any] = r) -> str:
            return _cell(row, g, m)

        rep = r["paper_reported_f1"]
        out.append(
            f"| {r['model']} | {cell('paper', 'f1')} | {cell('paper', 'roc_auc')} "
            f"| {cell('honest-U', 'f1')} | {cell('honest-U', 'roc_auc')} "
            f"| {cell('honest-U', 'pr_auc')} | {cell('honest-B', 'f1')} "
            f"| {cell('honest-B', 'roc_auc')} | {cell('honest-B', 'pr_auc')} "
            f"| {'n/a' if rep is None else f'{rep:.4f}'} |"
        )
    return "\n".join(out)


def mi_top(log: dict[str, Any], k: int = 10, fold: int = 0) -> list[tuple[int, str, float]]:
    """(rank, column, MI score) of the ``k`` best-ranked columns of one fold of one run log.

    The ranking is over the columns the Pearson filter kept (DEV-31); empty for a log that has
    no ``mi_ranking`` (a log written before it was recorded).
    """
    ranking = log["folds"][fold]["features"].get("mi_ranking", [])
    return [(i + 1, name, float(score)) for i, (name, score) in enumerate(ranking[:k])]


def mi_rank_of(log: dict[str, Any], column: str, fold: int = 0) -> tuple[int, int] | None:
    """(1-based MI rank of ``column``, number of ranked columns) in one fold; ``None`` if absent."""
    names = [n for n, _ in log["folds"][fold]["features"].get("mi_ranking", [])]
    return (names.index(column) + 1, len(names)) if column in names else None


def surviving_columns(log: dict[str, Any], prefix: str, fold: int = 0) -> list[str]:
    """Ranked (Pearson-kept) columns of one fold whose name starts with ``prefix``."""
    names = [n for n, _ in log["folds"][fold]["features"].get("mi_ranking", [])]
    return [n for n in names if n.startswith(prefix)]
