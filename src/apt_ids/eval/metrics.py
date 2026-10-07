"""The only place any evaluation metric is computed (CLAUDE.md §7; docs/DEVIATIONS.md DEV-29).

Implements paper §4 Eq. 1-6 (accuracy, precision, recall, F1, TNR = 1 - FPR, TPR = 1 - FNR), the
paper's "AUC" (hard-label balanced accuracy, DEV-15 / F1) and the score-based ROC-AUC and PR-AUC
(DEV-14). The positive class is the attack (label 1).

Degenerate cases are explicit, never silent: a ratio whose denominator is zero is ``None`` (not 0,
not NaN, so the run logs stay valid JSON). F1 follows Eq. 4 from precision and recall; it is 0.0
when there is no true positive but at least one false positive or negative, and ``None`` when
there is no positive and no predicted positive. ``roc_auc`` is ``None`` when ``y_true`` has one
class, ``pr_auc`` is ``None`` when it has no positive.

Curves (DEV-34): ``curve_grids`` samples the ROC and the precision-recall curve on a fixed grid so
that a run log can carry them in a few hundred numbers; the stored AUCs are the ones of the same
:class:`MetricsRow`.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
import numpy.typing as npt
from sklearn.metrics import (
    average_precision_score,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)

PAPER_AUC_LABEL = "paper_auc (hard-label, F1)"
COMBO_PROBA_NOTE = "combo predict/predict_proba disagree by construction (F1/DEV-28)"

METRIC_NAMES: tuple[str, ...] = (
    "accuracy",
    "precision",
    "recall",
    "specificity",
    "f1",
    "fpr",
    "fnr",
    "paper_auc",
    "roc_auc",
    "pr_auc",
)

IntArray = npt.NDArray[np.integer]
FloatArray = npt.NDArray[np.floating]


@dataclass(frozen=True)
class ConfusionCounts:
    """Hard-label confusion counts, attack = positive."""

    tp: int
    tn: int
    fp: int
    fn: int

    @property
    def n(self) -> int:
        return self.tp + self.tn + self.fp + self.fn

    @property
    def n_positive(self) -> int:
        return self.tp + self.fn

    def as_dict(self) -> dict[str, int]:
        return {"tp": self.tp, "tn": self.tn, "fp": self.fp, "fn": self.fn}


@dataclass(frozen=True)
class MetricsRow:
    """Every metric of one evaluated model on one test set. ``None`` = undefined (see module doc).

    ``paper_auc`` is the paper's "AUC" (``PAPER_AUC_LABEL``); ``roc_auc`` / ``pr_auc`` come from
    ``predict_proba`` and are ``None`` when no score was supplied. ``notes`` carries flags such as
    ``COMBO_PROBA_NOTE``.
    """

    confusion: ConfusionCounts
    accuracy: float | None
    precision: float | None
    recall: float | None
    specificity: float | None
    f1: float | None
    fpr: float | None
    fnr: float | None
    paper_auc: float | None
    roc_auc: float | None
    pr_auc: float | None
    notes: tuple[str, ...] = field(default=())

    def value(self, metric: str) -> float | None:
        if metric not in METRIC_NAMES:
            raise KeyError(f"unknown metric {metric!r}; known: {list(METRIC_NAMES)}")
        out: float | None = getattr(self, metric)
        return out

    def as_dict(self) -> dict[str, object]:
        """JSON-ready record: the ten metrics, the confusion counts and the notes."""
        return {
            **{m: self.value(m) for m in METRIC_NAMES},
            "confusion": self.confusion.as_dict(),
            "notes": list(self.notes),
        }


def balanced_accuracy(row: MetricsRow) -> float | None:
    """``(TPR + TNR) / 2`` of one metrics row; ``None`` when either rate is undefined (DEV-33).

    Numerically the paper's hard-label "AUC" (``paper_auc``, DEV-15); it is reported under its own
    name so that a column called AUC is always a score-based one.
    """
    if row.recall is None or row.specificity is None:
        return None
    return (row.recall + row.specificity) / 2.0


def _ratio(num: int, den: int) -> float | None:
    return num / den if den > 0 else None


def confusion_counts(
    y_true: Sequence[int] | IntArray, y_pred: Sequence[int] | IntArray
) -> ConfusionCounts:
    """Count TP/TN/FP/FN for 0/1 labels (attack = 1). Raises ``ValueError`` on bad input."""
    t = np.asarray(y_true)
    p = np.asarray(y_pred)
    if t.ndim != 1 or p.ndim != 1 or t.shape != p.shape:
        raise ValueError(
            f"y_true and y_pred must be 1-D and equal length, got {t.shape}, {p.shape}"
        )
    if t.size == 0:
        raise ValueError("cannot evaluate an empty test set")
    for name, arr in (("y_true", t), ("y_pred", p)):
        if not np.all(np.isin(arr, (0, 1))):
            raise ValueError(f"{name} must contain only 0 and 1")
    tp = int(np.sum((t == 1) & (p == 1)))
    tn = int(np.sum((t == 0) & (p == 0)))
    fp = int(np.sum((t == 0) & (p == 1)))
    fn = int(np.sum((t == 1) & (p == 0)))
    return ConfusionCounts(tp, tn, fp, fn)


def metrics_from_confusion(
    c: ConfusionCounts,
    roc_auc: float | None = None,
    pr_auc: float | None = None,
    notes: Sequence[str] = (),
) -> MetricsRow:
    """Eq. 1-6 and the paper's hard-label AUC from confusion counts (no data needed)."""
    accuracy = _ratio(c.tp + c.tn, c.n)
    precision = _ratio(c.tp, c.tp + c.fp)
    recall = _ratio(c.tp, c.tp + c.fn)
    specificity = _ratio(c.tn, c.tn + c.fp)
    fpr = _ratio(c.fp, c.fp + c.tn)
    fnr = _ratio(c.fn, c.fn + c.tp)
    f1: float | None
    if precision is not None and recall is not None and precision + recall > 0:
        f1 = 2.0 * precision * recall / (precision + recall)  # Eq. 4
    elif c.tp == 0 and (c.fp + c.fn) > 0:
        f1 = 0.0
    else:
        f1 = None
    paper_auc = (
        (recall + specificity) / 2.0 if recall is not None and specificity is not None else None
    )
    return MetricsRow(
        confusion=c,
        accuracy=accuracy,
        precision=precision,
        recall=recall,
        specificity=specificity,
        f1=f1,
        fpr=fpr,
        fnr=fnr,
        paper_auc=paper_auc,
        roc_auc=roc_auc,
        pr_auc=pr_auc,
        notes=tuple(notes),
    )


def evaluate(
    y_true: Sequence[int] | IntArray,
    y_pred: Sequence[int] | IntArray,
    y_score: Sequence[float] | FloatArray | None = None,
    notes: Sequence[str] = (),
) -> MetricsRow:
    """All metrics of one model on one test set.

    ``y_pred`` are hard 0/1 labels (the source of every Eq. 1-6 metric and of ``paper_auc``);
    ``y_score`` is the positive-class score from ``predict_proba[:, 1]`` and feeds ``roc_auc`` and
    ``pr_auc`` only. Implements paper §4 Eq. 1-6; DEV-14, DEV-15.
    """
    c = confusion_counts(y_true, y_pred)
    roc: float | None = None
    pr: float | None = None
    if y_score is not None:
        t = np.asarray(y_true)
        s = np.asarray(y_score, dtype=np.float64)
        if s.shape != t.shape:
            raise ValueError(f"y_score shape {s.shape} differs from y_true shape {t.shape}")
        if not np.all(np.isfinite(s)):
            raise ValueError("y_score contains NaN or infinity")
        if c.n_positive > 0 and c.n_positive < c.n:
            roc = float(roc_auc_score(t, s))
        if c.n_positive > 0:
            pr = float(average_precision_score(t, s))
    return metrics_from_confusion(c, roc, pr, notes)


@dataclass(frozen=True)
class MetricSummary:
    """Mean and sample standard deviation (ddof = 1) over the defined values of one metric."""

    mean: float | None
    std: float | None
    n: int

    def as_dict(self) -> dict[str, object]:
        return {"mean": self.mean, "std": self.std, "n": self.n}


def summarize_values(values: Sequence[float | None]) -> MetricSummary:
    """Mean/std over the non-``None`` values; ``std`` is ``None`` for fewer than two values."""
    defined = [v for v in values if v is not None]
    if not defined:
        return MetricSummary(None, None, 0)
    mean = math.fsum(defined) / len(defined)
    if len(defined) < 2:
        return MetricSummary(mean, None, len(defined))
    var = math.fsum((v - mean) ** 2 for v in defined) / (len(defined) - 1)
    return MetricSummary(mean, math.sqrt(var), len(defined))


def summarize(rows: Sequence[MetricsRow]) -> dict[str, MetricSummary]:
    """Per-metric :class:`MetricSummary` over several runs (seeds or folds) of one model."""
    return {m: summarize_values([r.value(m) for r in rows]) for m in METRIC_NAMES}


# ----------------------------------------------------------------------------------- curves
CURVE_GRID_POINTS = 200  # DEV-34 item 7: grid g_i = i / (n - 1), i = 0 .. n - 1
_GRID_EPS = 1e-12  # float slack when a curve vertex sits exactly on a grid value


def curve_grid(n_points: int = CURVE_GRID_POINTS) -> npt.NDArray[np.float64]:
    """The fixed grid ``i / (n_points - 1)`` of FPR (ROC) and recall (PR) values."""
    if n_points < 2:
        raise ValueError(f"a curve grid needs at least 2 points, got {n_points}")
    return np.linspace(0.0, 1.0, n_points)


def _binary_inputs(
    y_true: Sequence[int] | IntArray, y_score: Sequence[float] | FloatArray
) -> tuple[IntArray, FloatArray]:
    t = np.asarray(y_true)
    s = np.asarray(y_score, dtype=np.float64)
    if t.ndim != 1 or t.shape != s.shape:
        raise ValueError(f"y_true {t.shape} and y_score {s.shape} must be 1-D and equal length")
    if not np.all(np.isfinite(s)):
        raise ValueError("y_score contains NaN or infinity")
    if not np.all(np.isin(t, (0, 1))):
        raise ValueError("y_true must contain only 0 and 1")
    return t, s


def roc_curve_grid(
    y_true: Sequence[int] | IntArray,
    y_score: Sequence[float] | FloatArray,
    n_points: int = CURVE_GRID_POINTS,
) -> list[float] | None:
    """TPR on the FPR grid: the largest TPR of a ROC operating point with FPR <= the grid value.

    A realised operating point, no interpolation, non-decreasing in the grid value. ``None`` when
    ``y_true`` has one class (the curve is undefined, as ``roc_auc`` is).
    """
    t, s = _binary_inputs(y_true, y_score)
    n_pos = int(np.sum(t == 1))
    if n_pos == 0 or n_pos == t.size:
        return None
    fpr, tpr, _ = roc_curve(t, s, drop_intermediate=False)
    # fpr and tpr are both non-decreasing, fpr[0] == 0: the last vertex with fpr <= g has max tpr
    idx = np.searchsorted(fpr, curve_grid(n_points) + _GRID_EPS, side="right") - 1
    return [float(v) for v in tpr[idx]]


def pr_curve_grid(
    y_true: Sequence[int] | IntArray,
    y_score: Sequence[float] | FloatArray,
    n_points: int = CURVE_GRID_POINTS,
) -> list[float] | None:
    """Precision on the recall grid: the largest precision of an operating point with recall >= g.

    The usual interpolated precision, non-increasing in the grid value. ``None`` when ``y_true``
    has no positive (as ``pr_auc``).
    """
    t, s = _binary_inputs(y_true, y_score)
    if not np.any(t == 1):
        return None
    precision, recall, _ = precision_recall_curve(t, s)
    order = np.argsort(recall, kind="stable")  # recall ascending
    rec = recall[order]
    prec = precision[order]
    best_from_here = np.maximum.accumulate(prec[::-1])[::-1]  # max precision at recall >= rec[i]
    idx = np.searchsorted(rec, curve_grid(n_points) - _GRID_EPS, side="left")
    return [float(v) for v in best_from_here[idx]]


def tpr_at_fpr(
    y_true: Sequence[int] | IntArray, y_score: Sequence[float] | FloatArray, max_fpr: float
) -> float | None:
    """The largest TPR among the realised ROC operating points with FPR <= ``max_fpr``.

    Threshold-free (from scores), no interpolation: the same convention as :func:`roc_curve_grid`
    evaluated at one FPR value (DEV-38 item 7). ``None`` when ``y_true`` has one class.
    """
    if not 0.0 <= max_fpr <= 1.0:
        raise ValueError(f"max_fpr must be in [0, 1], got {max_fpr}")
    t, s = _binary_inputs(y_true, y_score)
    n_pos = int(np.sum(t == 1))
    if n_pos == 0 or n_pos == t.size:
        return None
    fpr, tpr, _ = roc_curve(t, s, drop_intermediate=False)
    idx = int(np.searchsorted(fpr, max_fpr + _GRID_EPS, side="right")) - 1
    return float(tpr[idx])


@dataclass(frozen=True)
class GroupRecall:
    """Recall of one group (an attack family) of positives: ``detected`` of ``n`` flagged."""

    group: str
    n: int
    detected: int

    @property
    def recall(self) -> float:
        return self.detected / self.n


def per_group_recall(
    groups: Sequence[str] | npt.NDArray[np.str_],
    y_true: Sequence[int] | IntArray,
    y_pred: Sequence[int] | IntArray,
) -> list[GroupRecall]:
    """Recall per group over the positive rows only, groups sorted by name (DEV-38 item 7).

    Rows with ``y_true == 0`` are ignored (their group, normally the benign class, has no recall).
    """
    g = np.asarray(groups).astype(str)
    c = confusion_counts(y_true, y_pred)  # validates shapes and 0/1 values
    del c
    t = np.asarray(y_true)
    p = np.asarray(y_pred)
    if g.shape != t.shape:
        raise ValueError(f"groups shape {g.shape} differs from y_true shape {t.shape}")
    pos = t == 1
    out: list[GroupRecall] = []
    for name in np.unique(g[pos]):
        sel = pos & (g == name)
        out.append(GroupRecall(str(name), int(sel.sum()), int((p[sel] == 1).sum())))
    return out


@dataclass(frozen=True)
class CurveRecord:
    """One model's ROC and PR curves on the fixed grid plus the scalar AUCs of the same row.

    ``roc_tpr[i]`` is the TPR at FPR ``i / (n - 1)``; ``pr_precision[i]`` the precision at recall
    ``i / (n - 1)``. ``roc_auc`` / ``pr_auc`` are copied from the :class:`MetricsRow`, never
    recomputed. A curve is ``None`` where its metric is undefined.
    """

    n_points: int
    roc_auc: float | None
    pr_auc: float | None
    roc_tpr: tuple[float, ...] | None
    pr_precision: tuple[float, ...] | None

    def as_dict(self) -> dict[str, object]:
        return {
            "n_points": self.n_points,
            "roc_auc": self.roc_auc,
            "pr_auc": self.pr_auc,
            "roc_tpr": None if self.roc_tpr is None else list(self.roc_tpr),
            "pr_precision": None if self.pr_precision is None else list(self.pr_precision),
        }


def curve_grids(
    y_true: Sequence[int] | IntArray,
    y_score: Sequence[float] | FloatArray,
    metrics: MetricsRow,
    n_points: int = CURVE_GRID_POINTS,
) -> CurveRecord:
    """Both curves of one scored test set; the AUCs come from ``metrics`` (same ``y_score``)."""
    roc = roc_curve_grid(y_true, y_score, n_points)
    pr = pr_curve_grid(y_true, y_score, n_points)
    return CurveRecord(
        n_points,
        metrics.roc_auc,
        metrics.pr_auc,
        None if roc is None else tuple(roc),
        None if pr is None else tuple(pr),
    )
