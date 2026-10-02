"""One loop body for every registered model (docs/ARCHITECTURE.md ``eval/``; CLAUDE.md §7).

Implements paper Fig. 1, "Build classifiers" / evaluation stages. ``run_classifier`` takes a
:class:`~apt_ids.models.base.Classifier`, fits it on the training matrix, predicts the test matrix
and returns the metrics and the wall times. It never branches on the model's name; the caller
passes ``notes`` (e.g. ``COMBO_PROBA_NOTE``) that belong on the resulting row.
"""

from __future__ import annotations

import time
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from apt_ids.eval.metrics import MetricsRow, evaluate
from apt_ids.models.base import Classifier, FeatureInput, LabelInput


@dataclass(frozen=True)
class ClassifierRun:
    """Metrics of one fitted-and-scored classifier plus its wall times (seconds)."""

    metrics: MetricsRow
    fit_seconds: float
    predict_seconds: float


def run_classifier(
    clf: Classifier,
    x_train: FeatureInput,
    y_train: LabelInput,
    x_test: FeatureInput,
    y_test: LabelInput,
    notes: Sequence[str] = (),
) -> ClassifierRun:
    """Fit ``clf`` on the train rows, score the test rows with ``predict`` and ``predict_proba``."""
    t0 = time.perf_counter()
    clf.fit(x_train, y_train)
    t1 = time.perf_counter()
    y_pred = clf.predict(x_test)
    y_score = clf.predict_proba(x_test)[:, 1]
    t2 = time.perf_counter()
    metrics = evaluate(np.asarray(y_test), y_pred, y_score, notes)
    return ClassifierRun(metrics, t1 - t0, t2 - t1)
