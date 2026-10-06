"""One loop body for every registered model (docs/ARCHITECTURE.md ``eval/``; CLAUDE.md §7).

Implements paper Fig. 1, "Build classifiers" / evaluation stages. ``run_classifier`` takes a
:class:`~apt_ids.models.base.Classifier`, fits it on the training matrix, predicts the test matrix
and returns the metrics and the wall times. It never branches on the model's name; the caller
passes ``notes`` (e.g. ``COMBO_PROBA_NOTE``) that belong on the resulting row.
"""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from apt_ids.eval.metrics import CurveRecord, MetricsRow, curve_grids, evaluate
from apt_ids.models.base import Classifier, FeatureInput, LabelInput


@dataclass(frozen=True)
class ClassifierRun:
    """Metrics of one fitted-and-scored classifier plus its wall times (seconds)."""

    metrics: MetricsRow
    fit_seconds: float
    predict_seconds: float
    curves: CurveRecord | None = None


def run_classifier(
    clf: Classifier,
    x_train: FeatureInput,
    y_train: LabelInput,
    x_test: FeatureInput,
    y_test: LabelInput,
    notes: Sequence[str] = (),
    curve_points: int | None = None,
) -> ClassifierRun:
    """Fit ``clf`` on the train rows, score the test rows with ``predict`` and ``predict_proba``.

    With ``curve_points`` the fixed-grid ROC / PR curves of the same scores are returned too
    (DEV-34); the metrics are computed exactly as without it.
    """
    t0 = time.perf_counter()
    clf.fit(x_train, y_train)
    t1 = time.perf_counter()
    y_pred = clf.predict(x_test)
    y_score = clf.predict_proba(x_test)[:, 1]
    t2 = time.perf_counter()
    y_true = np.asarray(y_test)
    metrics = evaluate(y_true, y_pred, y_score, notes)
    curves = None if curve_points is None else curve_grids(y_true, y_score, metrics, curve_points)
    return ClassifierRun(metrics, t1 - t0, t2 - t1, curves)


@dataclass(frozen=True)
class ClassifierViewsRun:
    """Metrics of one fitted classifier on several row subsets of one test matrix."""

    metrics: dict[str, MetricsRow]
    fit_seconds: float
    predict_seconds: float


def run_classifier_views(
    clf: Classifier,
    x_train: FeatureInput,
    y_train: LabelInput,
    x_test: FeatureInput,
    y_test: LabelInput,
    views: Mapping[str, npt.NDArray[np.int64]],
    notes: Sequence[str] = (),
) -> ClassifierViewsRun:
    """Fit once, predict the whole test matrix once, evaluate each named row subset (DEV-33).

    ``views`` maps a view name to positional row indices of ``x_test``. A row's prediction does
    not depend on the other rows, so scoring a subset of the predictions equals predicting the
    subset (M6b relies on this to avoid refitting per view).
    """
    t0 = time.perf_counter()
    clf.fit(x_train, y_train)
    t1 = time.perf_counter()
    y_pred = clf.predict(x_test)
    y_score = clf.predict_proba(x_test)[:, 1]
    t2 = time.perf_counter()
    y_true = np.asarray(y_test)
    out = {
        name: evaluate(y_true[idx], y_pred[idx], y_score[idx], notes) for name, idx in views.items()
    }
    return ClassifierViewsRun(out, t1 - t0, t2 - t1)
