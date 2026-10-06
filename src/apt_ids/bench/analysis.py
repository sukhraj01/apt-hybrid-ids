"""M6b aggregation: decomposition, ablation differences, sanity checks, cross-check, hybrids.

Implements docs/DEVIATIONS.md DEV-33 items 5, 6, 8, 9, 10 on the JSON logs written by
``bench/ablation.py`` (and, for the cross-check and the hybrid comparison, the M5 run logs read by
``bench/report.py``). Pure functions: nothing here fits a model, touches data or writes outside
``write_csv``. Every difference is computed per *unit* ``(fold seed, fold)`` between two cells that
share the fold assignment of real rows, then summarized with ``eval.metrics.summarize_values``
(sample std, ddof 1); no p-value and no threshold label is produced.
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NamedTuple

from apt_ids.bench import report
from apt_ids.bench.ablation import REPORTED_METRICS
from apt_ids.eval.metrics import MetricSummary, summarize_values

# (arm, view) selectors of the decomposition (DEV-33 item 5).
Cell = tuple[str, str]
QUANTITIES: dict[str, tuple[Cell, Cell]] = {
    "D_synth": (("L", "all"), ("L", "real")),
    "D_leak": (("L", "real"), ("H1", "natural")),
    "D_bal": (("H1", "natural"), ("H0", "natural")),
    "D_prev": (("H0", "natural"), ("H0", "P")),
}
DECOMP_METRICS: tuple[str, ...] = ("f1", "balanced_accuracy", "roc_auc", "pr_auc")
LEVEL_CELLS: tuple[Cell, ...] = (
    ("L", "all"),
    ("L", "real"),
    ("L", "real_P"),
    ("H1", "natural"),
    ("H1", "P"),
    ("H0", "natural"),
    ("H0", "P"),
)
# Arm / view pairs of the ablation (DEV-33 item 8): H0 natural and P, L* all, real and real_P.
ABLATION_CELLS: tuple[Cell, ...] = (
    ("H0", "natural"),
    ("H0", "P"),
    ("L", "all"),
    ("L", "real"),
    ("L", "real_P"),
)
# natural-vs-P pairs whose prevalence-invariant metrics must agree up to noise (item 6).
SANITY_PAIRS: tuple[tuple[Cell, Cell], ...] = (
    (("H0", "natural"), ("H0", "P")),
    (("H1", "natural"), ("H1", "P")),
    (("L", "real"), ("L", "real_P")),
)
SANITY_METRICS: tuple[str, ...] = ("recall", "specificity", "balanced_accuracy", "roc_auc")
# Cross-check against M5 (item 10): H0 <-> arm U, H1 <-> arm B.
CROSSCHECK_ARMS: dict[str, str] = {"H0": "U", "H1": "B"}
CROSSCHECK_METRICS: tuple[str, ...] = (
    "f1",
    "precision",
    "recall",
    "specificity",
    "roc_auc",
    "pr_auc",
)


class Selector(NamedTuple):
    dataset: str
    variant: str
    model: str
    arm: str
    view: str


Unit = tuple[int, int]  # (fold seed, fold)
Index = dict[Selector, dict[Unit, dict[str, float | None]]]


def load_unit_logs(directory: Path) -> list[dict[str, Any]]:
    """Every ``m6b_*.json`` in ``directory``, sorted by run id."""
    return [json.loads(p.read_text("utf-8")) for p in sorted(directory.glob("m6b_*.json"))]


def build_index(logs: Iterable[dict[str, Any]]) -> Index:
    """Metrics by (dataset, variant, model, arm, view) and unit; NOT RUN cells are absent."""
    index: Index = defaultdict(dict)
    for log in logs:
        for fold in log["folds"]:
            for arm in fold["arms"]:
                for m in arm["models"]:
                    if m["views"] is None:
                        continue
                    for view, metrics in m["views"].items():
                        sel = Selector(log["dataset"], log["variant"], m["model"], arm["arm"], view)
                        index[sel][(log["seed"], fold["fold"])] = {
                            k: metrics[k] for k in REPORTED_METRICS
                        }
    return dict(index)


def summarize_values_of(cells: dict[Unit, dict[str, float | None]], metric: str) -> MetricSummary:
    """Mean/std of one metric over the units of a cell (undefined values are skipped)."""
    return summarize_values([c[metric] for c in cells.values()])


def models_in(index: Index, dataset: str, variant: str = "main") -> list[str]:
    """Models with any cell for (dataset, variant), in first-seen order."""
    seen: list[str] = []
    for sel in index:
        if sel.dataset == dataset and sel.variant == variant and sel.model not in seen:
            seen.append(sel.model)
    return seen


def paired_values(
    index: Index, a: Selector, b: Selector, metric: str
) -> dict[Unit, tuple[float, float]]:
    """``(value in a, value in b)`` per unit where both are defined."""
    cells_a, cells_b = index.get(a, {}), index.get(b, {})
    out: dict[Unit, tuple[float, float]] = {}
    for unit, ma in cells_a.items():
        mb = cells_b.get(unit)
        if mb is None:
            continue
        va, vb = ma[metric], mb[metric]
        if va is not None and vb is not None:
            out[unit] = (va, vb)
    return out


@dataclass(frozen=True)
class DiffSummary:
    """One paired difference over units: mean, std, units defined, units strictly above zero."""

    dataset: str
    model: str
    quantity: str
    metric: str
    summary: MetricSummary
    n_positive: int

    @property
    def n(self) -> int:
        return self.summary.n


def summarize_diffs(
    dataset: str, model: str, quantity: str, metric: str, diffs: Sequence[float]
) -> DiffSummary:
    return DiffSummary(
        dataset,
        model,
        quantity,
        metric,
        summarize_values(list(diffs)),
        sum(1 for d in diffs if d > 0),
    )


def decomposition(index: Index, dataset: str) -> list[DiffSummary]:
    """D_synth, D_leak, D_bal, D_prev per model and metric (main variant; DEV-33 item 5)."""
    rows: list[DiffSummary] = []
    for model in models_in(index, dataset):
        for quantity, (ca, cb) in QUANTITIES.items():
            for metric in DECOMP_METRICS:
                pairs = paired_values(
                    index,
                    Selector(dataset, "main", model, *ca),
                    Selector(dataset, "main", model, *cb),
                    metric,
                )
                rows.append(
                    summarize_diffs(
                        dataset, model, quantity, metric, [a - b for a, b in pairs.values()]
                    )
                )
    return rows


@dataclass(frozen=True)
class LevelRow:
    """Mean and std over units of one metric in one (arm, view) cell."""

    dataset: str
    model: str
    arm: str
    view: str
    metric: str
    summary: MetricSummary


def levels(index: Index, dataset: str, variant: str = "main") -> list[LevelRow]:
    """Per model, arm, view and reported metric: mean/std over units (the table cells)."""
    rows: list[LevelRow] = []
    for model in models_in(index, dataset, variant):
        for arm, view in LEVEL_CELLS:
            cells = index.get(Selector(dataset, variant, model, arm, view), {})
            for metric in REPORTED_METRICS:
                vals = [c[metric] for c in cells.values()]
                rows.append(LevelRow(dataset, model, arm, view, metric, summarize_values(vals)))
    return rows


def ablation_diffs(index: Index, dataset: str) -> list[DiffSummary]:
    """With-port minus without-port, per model, arm/view cell and metric (DEV-33 item 8)."""
    rows: list[DiffSummary] = []
    for model in models_in(index, dataset, "ablation"):
        for arm, view in ABLATION_CELLS:
            for metric in REPORTED_METRICS:
                pairs = paired_values(
                    index,
                    Selector(dataset, "main", model, arm, view),
                    Selector(dataset, "ablation", model, arm, view),
                    metric,
                )
                quantity = f"with-without {arm}/{view}"
                diffs = [a - b for a, b in pairs.values()]
                rows.append(summarize_diffs(dataset, model, quantity, metric, diffs))
    return rows


@dataclass(frozen=True)
class SanityRow:
    """Largest natural-vs-P absolute difference of a prevalence-invariant metric (item 6)."""

    dataset: str
    pair: str
    metric: str
    max_abs_diff: float | None
    where: str
    n_pairs: int


def prevalence_sanity(index: Index, dataset: str) -> list[SanityRow]:
    """Per (arm pair, metric): the maximum over models and units of |natural - P|."""
    rows: list[SanityRow] = []
    for ca, cb in SANITY_PAIRS:
        for metric in SANITY_METRICS:
            best: float | None = None
            where = ""
            n = 0
            for model in models_in(index, dataset):
                pairs = paired_values(
                    index,
                    Selector(dataset, "main", model, *ca),
                    Selector(dataset, "main", model, *cb),
                    metric,
                )
                for unit, (va, vb) in pairs.items():
                    n += 1
                    d = abs(va - vb)
                    if best is None or d > best:
                        best, where = d, f"{model} seed {unit[0]} fold {unit[1]}"
            rows.append(SanityRow(dataset, f"{ca[0]}/{ca[1]} vs {cb[1]}", metric, best, where, n))
    return rows


def mi_means(
    logs: Iterable[dict[str, Any]], dataset: str, variant: str, arm: str, top: int = 10
) -> list[tuple[str, float, int, int]]:
    """Top ``top`` features by mean MI score over the (seed, fold) fits of one arm.

    Returns ``(feature, mean score over the fits where it survived Pearson, fits where it
    survived, fits)``, best mean first. Only the fits of ``dataset`` / ``variant`` count.
    """
    sums: dict[str, float] = defaultdict(float)
    counts: dict[str, int] = defaultdict(int)
    fits = 0
    for log in logs:
        if log["dataset"] != dataset or log["variant"] != variant:
            continue
        for fold in log["folds"]:
            for a in fold["arms"]:
                if a["arm"] != arm or a["features"] is None:
                    continue
                fits += 1
                for name, score in a["features"]["mi_ranking"]:
                    sums[name] += score
                    counts[name] += 1
    ranked = sorted(sums, key=lambda f: sums[f] / counts[f], reverse=True)[:top]
    return [(f, sums[f] / counts[f], counts[f], fits) for f in ranked]


def mi_top_single(
    logs: Iterable[dict[str, Any]],
    dataset: str,
    variant: str,
    arm: str,
    seed: int = 0,
    fold: int = 0,
    top: int = 10,
) -> list[tuple[str, float]]:
    """The ``top`` best-ranked columns by MI of one fit (the M5 convention: seed 0, fold 0)."""
    for log in logs:
        if log["dataset"] != dataset or log["variant"] != variant or log["seed"] != seed:
            continue
        for f in log["folds"]:
            if f["fold"] != fold:
                continue
            for a in f["arms"]:
                if a["arm"] == arm and a["features"] is not None:
                    return [(n, float(sc)) for n, sc in a["features"]["mi_ranking"][:top]]
    return []


@dataclass(frozen=True)
class CrossRow:
    """Largest |M6b - M5| over folds and metrics for one (dataset, arm pair, model)."""

    dataset: str
    pair: str
    model: str
    max_abs_diff: float
    metric: str
    fold: int
    n_diffs: int
    count_mismatch: bool


def crosscheck(
    m6b_logs: Iterable[dict[str, Any]], m5_logs: Sequence[dict[str, Any]], dataset: str
) -> list[CrossRow]:
    """H0 vs arm U and H1 vs arm B, fold seed 0, per fold and model (DEV-33 item 10)."""
    rows: list[CrossRow] = []
    mine = [
        log
        for log in m6b_logs
        if log["dataset"] == dataset and log["variant"] == "main" and log["seed"] == 0
    ]
    if not mine:
        return rows
    log = mine[0]
    for arm, m5_arm in CROSSCHECK_ARMS.items():
        theirs = [x for x in m5_logs if x["mode"] == "honest" and x["arm"] == m5_arm]
        if not theirs:
            continue
        m5 = {(f["fold"]): f for f in theirs[0]["folds"]}
        per_model: dict[str, list[tuple[float, str, int]]] = defaultdict(list)
        mismatch: dict[str, bool] = defaultdict(bool)
        for fold in log["folds"]:
            arm_rec = next(a for a in fold["arms"] if a["arm"] == arm)
            ref = m5[fold["fold"]]
            same = (
                arm_rec["n_train"] == ref["n_train"]
                and fold["n_real_test"] == ref["n_test"]
                and fold["real_test_counts"] == ref["test_label_counts"]
            )
            ref_models = {m["model"]: m for m in ref["models"]}
            for m in arm_rec["models"]:
                if m["views"] is None or ref_models.get(m["model"], {}).get("metrics") is None:
                    continue
                mismatch[m["model"]] |= not same
                for metric in CROSSCHECK_METRICS:
                    a, b = m["views"]["natural"][metric], ref_models[m["model"]]["metrics"][metric]
                    if a is not None and b is not None:
                        per_model[m["model"]].append((abs(a - b), metric, fold["fold"]))
        for model, diffs in per_model.items():
            d, metric, fold_no = max(diffs)
            pair = f"{arm} vs arm {m5_arm}"
            rows.append(
                CrossRow(dataset, pair, model, d, metric, fold_no, len(diffs), mismatch[model])
            )
    return rows


@dataclass(frozen=True)
class HybridRow:
    """One dataset of the hybrid comparison (DEV-33 item 9); gaps are absolute F1 differences."""

    dataset: str
    paper_f1: float
    paper_precision: float | None
    paper_recall: float | None
    combo_f1: float | None
    combo_precision: float | None
    combo_recall: float | None
    proba_f1: float | None
    proba_precision: float | None
    proba_recall: float | None

    @staticmethod
    def _gap(ours: float | None, paper: float) -> float | None:
        return None if ours is None else abs(ours - paper)

    @property
    def combo_gap(self) -> float | None:
        return self._gap(self.combo_f1, self.paper_f1)

    @property
    def proba_gap(self) -> float | None:
        return self._gap(self.proba_f1, self.paper_f1)

    @property
    def closer(self) -> str | None:
        """The variant with the smaller F1 gap (``None`` on a tie or a missing value)."""
        a, b = self.combo_gap, self.proba_gap
        if a is None or b is None or a == b:
            return None
        return "hybrid_combo" if a < b else "hybrid_proba_avg"


def _recall_above_precision(p: float | None, r: float | None) -> bool | None:
    return None if p is None or r is None else r > p


def hybrid_comparison(
    paper_logs: dict[str, Sequence[dict[str, Any]]],
    reported: dict[str, dict[str, dict[str, float]]],
) -> list[HybridRow]:
    """Per dataset: paper_mode means (over the seed logs) of both hybrids against the paper's row.

    ``paper_logs`` maps dataset name to its M5 ``paper_mode`` logs; ``reported`` maps the dataset
    name to ``report.paper_reported(...)`` for it (the paper's ``hybrid-rf-xgb`` row is used).
    """
    rows: list[HybridRow] = []
    for dataset, logs in paper_logs.items():
        paper = reported[dataset]["hybrid-rf-xgb"]

        def mean(model: str, metric: str, logs: Sequence[dict[str, Any]] = logs) -> float | None:
            return report.metric_summary(logs, model, metric).mean

        rows.append(
            HybridRow(
                dataset,
                paper["f1"],
                paper.get("prec"),
                paper.get("rec"),
                mean("hybrid_combo", "f1"),
                mean("hybrid_combo", "precision"),
                mean("hybrid_combo", "recall"),
                mean("hybrid_proba_avg", "f1"),
                mean("hybrid_proba_avg", "precision"),
                mean("hybrid_proba_avg", "recall"),
            )
        )
    return rows


def hybrid_counts(rows: Sequence[HybridRow]) -> dict[str, int]:
    """Datasets where each hybrid variant has the smaller F1 gap, and the number of ties."""
    out = {"hybrid_combo": 0, "hybrid_proba_avg": 0, "tie": 0}
    for r in rows:
        out[r.closer or "tie"] += 1
    return out


def hybrid_recall_above_precision(row: HybridRow) -> dict[str, bool | None]:
    """Whether recall exceeds precision, for the paper's hybrid and for both of ours."""
    return {
        "paper": _recall_above_precision(row.paper_precision, row.paper_recall),
        "hybrid_combo": _recall_above_precision(row.combo_precision, row.combo_recall),
        "hybrid_proba_avg": _recall_above_precision(row.proba_precision, row.proba_recall),
    }


def write_csv(path: Path, header: Sequence[str], rows: Iterable[Sequence[object]]) -> None:
    """Write a CSV; floats at six decimals, ``None`` as an empty cell."""

    def cell(v: object) -> str:
        if v is None:
            return ""
        if isinstance(v, float):
            return f"{v:.6f}"
        return str(v)

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(header)
        for r in rows:
            w.writerow([cell(v) for v in r])
