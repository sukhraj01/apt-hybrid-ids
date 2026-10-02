"""The ``Classifier`` protocol and the input guard every model shares.

Implements paper Fig. 1, "Build classifiers" stage (docs/ALGORITHMS.md; docs/ARCHITECTURE.md
``models/``). All 14 paper models and the honest hybrid variant expose the same
``fit`` / ``predict`` / ``predict_proba`` so ``eval.run_classifier`` has one call site.

Models receive finished numeric matrices only: no encoding, selection or scaling happens here
(those are fitted steps in ``preprocess/``, fitted on the training rows by the caller). The guard
rejects what a model must never see: non-numeric columns (``source_file``, label strings,
timestamps), any column the caller lists as ``forbidden`` (metadata and label columns), non-finite
values, labels other than 0/1, and a ``predict`` matrix whose columns differ from the ``fit`` one.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from typing import Protocol, Self

import numpy as np
import numpy.typing as npt
import pandas as pd

FloatMatrix = npt.NDArray[np.float64]
IntVector = npt.NDArray[np.int64]
FeatureInput = pd.DataFrame | npt.NDArray[np.generic]
LabelInput = pd.Series | Sequence[int] | npt.NDArray[np.generic]


class ModelInputError(ValueError):
    """A model was handed something it must not see; the message says what and why."""


class Classifier(Protocol):
    """scikit-learn style binary classifier (labels 0 = normal, 1 = anomalous).

    ``predict`` returns int64 labels in {0, 1}; ``predict_proba`` returns an ``(n, 2)`` float
    array whose column 1 is the score of the positive (anomalous) class.
    """

    def fit(self, x: FeatureInput, y: LabelInput) -> Self: ...

    def predict(self, x: FeatureInput) -> IntVector: ...

    def predict_proba(self, x: FeatureInput) -> FloatMatrix: ...


class InputGuard:
    """Validates the matrices a model sees; remembers the ``fit`` columns for ``predict``."""

    def __init__(self, forbidden_columns: Collection[str] = ()) -> None:
        self._forbidden = frozenset(forbidden_columns)
        self._columns: list[str] | None = None
        self._n_features: int | None = None

    def fit_x(self, x: FeatureInput) -> FloatMatrix:
        """Validate and convert the training features; record their columns."""
        arr, cols = self._convert(x)
        self._columns = cols
        self._n_features = arr.shape[1]
        return arr

    def predict_x(self, x: FeatureInput) -> FloatMatrix:
        """Validate and convert evaluation features against the ``fit`` columns."""
        if self._n_features is None:
            raise ModelInputError("predict called before fit")
        arr, cols = self._convert(x)
        if arr.shape[1] != self._n_features:
            raise ModelInputError(f"expected {self._n_features} features, got {arr.shape[1]}")
        if cols is not None and self._columns is not None and cols != self._columns:
            raise ModelInputError("predict columns differ from the columns seen in fit")
        return arr

    @staticmethod
    def fit_y(y: LabelInput, n_rows: int) -> IntVector:
        """Validate the training labels: 1-D, length ``n_rows``, values in {0, 1}, both present."""
        arr = np.asarray(y)
        if arr.ndim != 1 or arr.shape[0] != n_rows:
            raise ModelInputError(f"y must be 1-D with {n_rows} rows, got shape {arr.shape}")
        if arr.dtype.kind not in "biu" and not (
            arr.dtype.kind == "f" and np.all(np.isin(arr, (0.0, 1.0)))
        ):
            raise ModelInputError(f"y must hold the integer labels 0/1, got dtype {arr.dtype}")
        out = arr.astype(np.int64)
        if not np.all(np.isin(out, (0, 1))):
            raise ModelInputError("y must contain only 0 and 1")
        if len(np.unique(out)) != 2:
            raise ModelInputError("y must contain both classes to fit a classifier")
        return out

    def _convert(self, x: FeatureInput) -> tuple[FloatMatrix, list[str] | None]:
        cols: list[str] | None = None
        if isinstance(x, pd.DataFrame):
            cols = [str(c) for c in x.columns]
            banned = sorted(self._forbidden.intersection(cols))
            if banned:
                raise ModelInputError(f"forbidden (metadata/label) columns in features: {banned}")
            bad = [str(c) for c, t in x.dtypes.items() if not pd.api.types.is_numeric_dtype(t)]
            if bad:
                raise ModelInputError(f"non-numeric feature columns: {bad}")
            arr = x.to_numpy(dtype=np.float64)
        else:
            raw = np.asarray(x)
            if raw.dtype.kind not in "biuf":
                raise ModelInputError(f"features must be numeric, got dtype {raw.dtype}")
            arr = raw.astype(np.float64)
        if arr.ndim != 2 or arr.shape[0] == 0 or arr.shape[1] == 0:
            raise ModelInputError(f"features must be a non-empty 2-D matrix, got {arr.shape}")
        if not np.all(np.isfinite(arr)):
            raise ModelInputError("features contain NaN or infinity")
        return arr, cols


class EstimatorClassifier:
    """Adapter giving a scikit-learn-style estimator the ``Classifier`` protocol and the guard."""

    def __init__(self, estimator: object, forbidden_columns: Collection[str] = ()) -> None:
        self.estimator = estimator
        self._guard = InputGuard(forbidden_columns)

    def fit(self, x: FeatureInput, y: LabelInput) -> Self:
        xa = self._guard.fit_x(x)
        ya = self._guard.fit_y(y, xa.shape[0])
        self.estimator.fit(xa, ya)  # type: ignore[attr-defined]
        return self

    def predict(self, x: FeatureInput) -> IntVector:
        out = self.estimator.predict(self._guard.predict_x(x))  # type: ignore[attr-defined]
        return np.asarray(out).astype(np.int64)

    def predict_proba(self, x: FeatureInput) -> FloatMatrix:
        out = self.estimator.predict_proba(self._guard.predict_x(x))  # type: ignore[attr-defined]
        return np.asarray(out, dtype=np.float64)
