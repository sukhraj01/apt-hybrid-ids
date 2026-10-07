"""Validation-selected decision threshold (docs/DEVIATIONS.md DEV-38 item 5, arms R2 and R3).

The threshold is chosen from validation rows only: the lowest score threshold such that at most a
target share of the validation negatives scores at or above it. A row is predicted positive iff
``score >= threshold`` (the rule ``HybridProbaAvg.predict`` uses at 0.5). Test rows are never
passed to this module by the pipeline, and nothing here fits a model.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from apt_ids.eval.metrics import confusion_counts


@dataclass(frozen=True)
class ThresholdSelection:
    """The chosen threshold and what it did on the rows it was chosen from."""

    threshold: float
    target_fpr: float
    n_negative: int
    n_positive: int
    validation_fpr: float | None
    validation_recall: float | None

    def as_dict(self) -> dict[str, object]:
        return {
            "threshold": self.threshold,
            "target_fpr": self.target_fpr,
            "n_negative": self.n_negative,
            "n_positive": self.n_positive,
            "validation_fpr": self.validation_fpr,
            "validation_recall": self.validation_recall,
        }


def select_threshold(
    y_val: Sequence[int] | npt.NDArray[np.integer],
    score_val: Sequence[float] | npt.NDArray[np.floating],
    max_fpr: float,
) -> ThresholdSelection:
    """The lowest threshold whose FPR on the validation rows is <= ``max_fpr``.

    With ``k = floor(max_fpr * n_negative)`` and ``s_(k+1)`` the (k+1)-th largest negative score,
    the threshold is ``nextafter(s_(k+1), +inf)``: at most ``k`` negatives score ``>=`` it and no
    lower float does that (ties at ``s_(k+1)`` fall below it). With ``n_negative <= k`` the
    threshold is 0.0. Raises ``ValueError`` without a negative row or on a non-finite score.
    """
    if not 0.0 <= max_fpr < 1.0:
        raise ValueError(f"max_fpr must be in [0, 1), got {max_fpr}")
    y = np.asarray(y_val)
    s = np.asarray(score_val, dtype=np.float64)
    if y.ndim != 1 or y.shape != s.shape:
        raise ValueError(f"y_val {y.shape} and score_val {s.shape} must be 1-D and equal length")
    if not np.all(np.isfinite(s)):
        raise ValueError("score_val contains NaN or infinity")
    neg = np.sort(s[y == 0])[::-1]
    if neg.size == 0:
        raise ValueError("no negative validation row: the threshold is undefined")
    k = math.floor(max_fpr * neg.size + 1e-9)
    threshold = 0.0 if neg.size <= k else float(np.nextafter(neg[k], np.inf))
    counts = confusion_counts(y, (s >= threshold).astype(np.int64))
    fpr = counts.fp / (counts.fp + counts.tn)
    n_pos = counts.tp + counts.fn
    recall = counts.tp / n_pos if n_pos else None
    return ThresholdSelection(threshold, max_fpr, int(neg.size), int(n_pos), fpr, recall)
