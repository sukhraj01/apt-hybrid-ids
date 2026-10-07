"""The hybrid RF + XGBoost model of Algorithm 1, in two variants.

Implements Alg. 1, hybrid fit/predict (docs/ALGORITHMS.md; docs/DEVIATIONS.md DEV-09, DEV-27,
DEV-28).

* ``HybridCombo`` (``hybrid_combo``, ``paper_mode``): the real combo ``SimpleClassifierAggregator``
  with ``method='average'``, exactly the paper's code path. In combo 0.1.3 ``predict()`` averages
  the base models' **hard** labels and thresholds at 0.5, which for two estimators is an OR rule
  (DEV-09 Amendment); ``predict_proba()`` is combo's separate soft average.
* ``HybridProbaAvg`` (``hybrid_proba_avg``, ``honest_mode`` variant): mean of the two models'
  ``predict_proba`` thresholded at 0.5.

Both use the same base models: ``RandomForestClassifier(n_estimators=100, max_depth=4)`` and
``XGBClassifier(n_estimators=100, learning_rate=1.0, max_depth=4)``, the one reading of
Algorithm 1's parameter block that is internally consistent (docs/PAPER_NOTES.md §3.3 [GAP]).
Every other argument is the library default; ``random_state`` is the run seed.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from typing import Any, Self

import numpy as np
from combo.models.classifier_comb import SimpleClassifierAggregator
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

from apt_ids.models.base import (
    FeatureInput,
    FloatMatrix,
    InputGuard,
    IntVector,
    LabelInput,
)

HYBRID_N_ESTIMATORS = 100
HYBRID_XGB_LEARNING_RATE = 1.0
HYBRID_MAX_DEPTH = 4
HYBRID_THRESHOLD = 0.5


def make_hybrid_base_models(seed: int, n_jobs: int = 1) -> tuple[Any, Any]:
    """Algorithm 1's ``[RandomForestClassifier(), XGBClassifier()]`` with its parameter block."""
    rf = RandomForestClassifier(
        n_estimators=HYBRID_N_ESTIMATORS,
        max_depth=HYBRID_MAX_DEPTH,
        random_state=seed,
        n_jobs=n_jobs,
    )
    xgb = XGBClassifier(
        n_estimators=HYBRID_N_ESTIMATORS,
        learning_rate=HYBRID_XGB_LEARNING_RATE,
        max_depth=HYBRID_MAX_DEPTH,
        random_state=seed,
        n_jobs=n_jobs,
    )
    return rf, xgb


def make_weighted_base_models(
    seed: int, n_negative: int, n_positive: int, n_jobs: int = 1
) -> tuple[Any, Any]:
    """Algorithm 1's base models with class weights (DEV-38 item 5, arm R1; nothing else changed).

    ``RandomForestClassifier(class_weight="balanced_subsample")`` and
    ``XGBClassifier(scale_pos_weight=n_negative / n_positive)``, the counts taken on the rows the
    caller fits on. Raises ``ValueError`` if either class is empty.
    """
    if n_negative < 1 or n_positive < 1:
        raise ValueError(
            f"both classes need rows, got {n_negative} negative, {n_positive} positive"
        )
    rf = RandomForestClassifier(
        n_estimators=HYBRID_N_ESTIMATORS,
        max_depth=HYBRID_MAX_DEPTH,
        class_weight="balanced_subsample",
        random_state=seed,
        n_jobs=n_jobs,
    )
    xgb = XGBClassifier(
        n_estimators=HYBRID_N_ESTIMATORS,
        learning_rate=HYBRID_XGB_LEARNING_RATE,
        max_depth=HYBRID_MAX_DEPTH,
        scale_pos_weight=n_negative / n_positive,
        random_state=seed,
        n_jobs=n_jobs,
    )
    return rf, xgb


class HybridCombo:
    """Paper-faithful hybrid: combo's ``SimpleClassifierAggregator(method='average')``."""

    def __init__(
        self,
        seed: int,
        n_jobs: int = 1,
        forbidden_columns: Collection[str] = (),
        base_models: Sequence[Any] | None = None,
    ) -> None:
        self.base_models: list[Any] = (
            list(base_models)
            if base_models is not None
            else list(make_hybrid_base_models(seed, n_jobs))
        )
        self.aggregator = SimpleClassifierAggregator(
            self.base_models, method="average", threshold=HYBRID_THRESHOLD
        )
        self._guard = InputGuard(forbidden_columns)

    def fit(self, x: FeatureInput, y: LabelInput) -> Self:
        """Implements Alg. 1, ``Hyb_model.fit(traindata)``: fits both base models on the rows."""
        xa = self._guard.fit_x(x)
        self.aggregator.fit(xa, self._guard.fit_y(y, xa.shape[0]))
        return self

    def predict(self, x: FeatureInput) -> IntVector:
        """combo's ``predict``: hard-label mean >= 0.5 (an OR for two estimators)."""
        return np.asarray(self.aggregator.predict(self._guard.predict_x(x))).astype(np.int64)

    def predict_proba(self, x: FeatureInput) -> FloatMatrix:
        """combo's ``predict_proba``: the soft average of the base models' probabilities."""
        out = self.aggregator.predict_proba(self._guard.predict_x(x))
        return np.asarray(out, dtype=np.float64)


class HybridProbaAvg:
    """Honest variant: mean of the base models' probabilities, thresholded at 0.5."""

    def __init__(
        self,
        seed: int,
        n_jobs: int = 1,
        forbidden_columns: Collection[str] = (),
        base_models: Sequence[Any] | None = None,
    ) -> None:
        self.base_models: list[Any] = (
            list(base_models)
            if base_models is not None
            else list(make_hybrid_base_models(seed, n_jobs))
        )
        self._guard = InputGuard(forbidden_columns)

    def fit(self, x: FeatureInput, y: LabelInput) -> Self:
        xa = self._guard.fit_x(x)
        ya = self._guard.fit_y(y, xa.shape[0])
        for model in self.base_models:
            model.fit(xa, ya)
        return self

    def predict_proba(self, x: FeatureInput) -> FloatMatrix:
        xa = self._guard.predict_x(x)
        p = np.mean([np.asarray(m.predict_proba(xa))[:, 1] for m in self.base_models], axis=0)
        return np.column_stack([1.0 - p, p]).astype(np.float64)

    def predict(self, x: FeatureInput) -> IntVector:
        return (self.predict_proba(x)[:, 1] >= HYBRID_THRESHOLD).astype(np.int64)
