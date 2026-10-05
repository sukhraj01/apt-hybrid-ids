"""Fitted preprocessing steps: one-hot, Pearson filter, mutual-information selector, scaler.

Each step is ``fit(x_train, y_train)`` then ``transform(x)``: all state is learned from the rows
passed to ``fit`` and exposed as a trailing-underscore attribute; ``transform`` applies it unchanged
to any other rows (docs/ARCHITECTURE.md D2). Only the label-using step
(:class:`MutualInfoSelector`) needs ``y``; none may be fitted on held-out rows. The steps take and
return ``pandas.DataFrame`` with the column names preserved, so a downstream step (and a reader)
can see which feature is which.

``preprocess/`` depends on ``util`` only; the sklearn calls are ``feature_selection`` and
``preprocessing``, never ``sklearn.metrics`` (CLAUDE.md §7).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, Self

import numpy as np
import pandas as pd
from sklearn.feature_selection import mutual_info_classif
from sklearn.preprocessing import StandardScaler


class FittedStep(Protocol):
    """The shape every fitted step has."""

    def fit(self, x: pd.DataFrame, y: pd.Series | None = None) -> Self: ...

    def transform(self, x: pd.DataFrame) -> pd.DataFrame: ...


def _category_label(value: object) -> str:
    """``6.0`` -> ``"6"``: a float-typed Protocol column yields ``Protocol_6`` (paper Fig. 8)."""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


class OneHotEncoder:
    """One-hot encode ``columns`` that are present; unseen categories encode to all zeros.

    Implements paper Fig. 8 (``Protocol_6`` / ``Protocol_0`` are one-hot columns). Label-free. The
    category set per column is learned in ``fit`` (sorted, so deterministic); each encoded column
    is replaced, at the end of the frame, by float64 ``<column>_<category>`` indicators. Columns in
    ``columns`` that the frame lacks are skipped ("where present") and listed in
    ``skipped_columns_``.
    """

    def __init__(self, columns: Sequence[str]) -> None:
        self.columns = tuple(columns)
        self.categories_: dict[str, list[object]] = {}
        self.encoded_names_: dict[str, tuple[str, ...]] = {}
        self.skipped_columns_: tuple[str, ...] = ()
        self._fitted = False

    def fit(self, x: pd.DataFrame, y: pd.Series | None = None) -> Self:
        present = [c for c in self.columns if c in x.columns]
        self.skipped_columns_ = tuple(c for c in self.columns if c not in x.columns)
        self.categories_ = {c: sorted(x[c].dropna().unique().tolist()) for c in present}
        self.encoded_names_ = {
            c: tuple(f"{c}_{_category_label(cat)}" for cat in cats)
            for c, cats in self.categories_.items()
        }
        self._fitted = True
        return self

    def transform(self, x: pd.DataFrame) -> pd.DataFrame:
        if not self._fitted:
            raise RuntimeError("OneHotEncoder is not fitted")
        parts: list[pd.DataFrame] = []
        for col, cats in self.categories_.items():
            data = {
                f"{col}_{_category_label(cat)}": (x[col] == cat).to_numpy(dtype="float64")
                for cat in cats
            }
            parts.append(pd.DataFrame(data, index=x.index))
        rest = x.drop(columns=list(self.categories_))
        return pd.concat([rest, *parts], axis=1)


class PearsonFilter:
    """Drop one column of every pair whose absolute Pearson correlation exceeds ``threshold``.

    Implements paper §3.2 / Fig. 9 ("correlated more than 90%"). Convention (ARCHITECTURE
    ``features/`` design decision): take the absolute correlation matrix, its upper triangle, and
    drop the column with the HIGHER column index of every pair above the threshold, i.e. keep the
    first column in frame order. A constant column has an undefined correlation (NaN) and is never
    dropped here. Label-free but fitted: the drop list is learned from the rows passed to ``fit``.
    """

    def __init__(self, threshold: float = 0.90) -> None:
        if not 0.0 < threshold < 1.0:
            raise ValueError(f"threshold must be in (0, 1), got {threshold}")
        self.threshold = threshold
        self.drop_columns_: tuple[str, ...] = ()
        self.kept_columns_: tuple[str, ...] = ()
        self._fitted = False

    def fit(self, x: pd.DataFrame, y: pd.Series | None = None) -> Self:
        corr = x.corr(method="pearson").abs().to_numpy()
        upper = np.triu(np.ones(corr.shape, dtype=bool), k=1)
        hit = np.zeros(corr.shape, dtype=bool)
        with np.errstate(invalid="ignore"):
            hit[upper] = corr[upper] > self.threshold
        drop_mask = hit.any(axis=0)
        cols = list(x.columns)
        self.drop_columns_ = tuple(c for c, d in zip(cols, drop_mask, strict=True) if d)
        self.kept_columns_ = tuple(c for c, d in zip(cols, drop_mask, strict=True) if not d)
        self._fitted = True
        return self

    def transform(self, x: pd.DataFrame) -> pd.DataFrame:
        if not self._fitted:
            raise RuntimeError("PearsonFilter is not fitted")
        return x[list(self.kept_columns_)]


class MutualInfoSelector:
    """Keep the ``k`` columns with the highest mutual information with the label.

    Implements paper §3.2 / Fig. 9 (top 30 by mutual information; DEV-04 extends it to all four
    datasets with ``k = min(30, n_features)``, which this class applies when fewer than ``k``
    columns exist). Label-using: ``fit`` needs training ``y`` and must never see held-out rows.
    Scores come from ``sklearn.feature_selection.mutual_info_classif(random_state=seed)``; ties are
    broken by column order. ``transform`` returns the selected columns in frame order; the ranking
    (best first) is ``ranking_``.
    """

    def __init__(self, k: int = 30, seed: int = 0) -> None:
        if k < 1:
            raise ValueError(f"k must be >= 1, got {k}")
        self.k = k
        self.seed = seed
        self.scores_: pd.Series | None = None
        self.ranking_: tuple[str, ...] = ()
        self.selected_columns_: tuple[str, ...] = ()

    def fit(self, x: pd.DataFrame, y: pd.Series | None = None) -> Self:
        if y is None:
            raise ValueError("MutualInfoSelector.fit needs the training labels")
        scores = mutual_info_classif(
            x.to_numpy(dtype="float64"), y.to_numpy(), random_state=self.seed
        )
        self.scores_ = pd.Series(scores, index=x.columns)
        order = np.argsort(-scores, kind="stable")
        self.ranking_ = tuple(str(x.columns[i]) for i in order)
        top = set(self.ranking_[: self.k])
        self.selected_columns_ = tuple(str(c) for c in x.columns if c in top)
        return self

    def transform(self, x: pd.DataFrame) -> pd.DataFrame:
        if self.scores_ is None:
            raise RuntimeError("MutualInfoSelector is not fitted")
        return x[list(self.selected_columns_)]


class Standardizer:
    """Standard scaling (zero mean, unit variance) with ``mean_`` / ``scale_`` learned in ``fit``.

    Implements paper §3.2 standardisation (done after the split, on the training rows only;
    DEV-17). A thin ``StandardScaler`` wrapper that keeps column names and the row index.
    """

    def __init__(self) -> None:
        self._scaler = StandardScaler()
        self.columns_: tuple[str, ...] = ()
        self.mean_: np.ndarray[tuple[int], np.dtype[np.float64]] | None = None
        self.scale_: np.ndarray[tuple[int], np.dtype[np.float64]] | None = None

    def fit(self, x: pd.DataFrame, y: pd.Series | None = None) -> Self:
        self._scaler.fit(x.to_numpy(dtype="float64"))
        self.columns_ = tuple(str(c) for c in x.columns)
        self.mean_ = np.asarray(self._scaler.mean_, dtype="float64")
        self.scale_ = np.asarray(self._scaler.scale_, dtype="float64")
        return self

    def transform(self, x: pd.DataFrame) -> pd.DataFrame:
        if self.mean_ is None:
            raise RuntimeError("Standardizer is not fitted")
        if tuple(str(c) for c in x.columns) != self.columns_:
            raise ValueError("Standardizer.transform: columns differ from the fitted columns")
        out = self._scaler.transform(x.to_numpy(dtype="float64"))
        return pd.DataFrame(out, columns=x.columns, index=x.index)


def fit_transform(step: FittedStep, x: pd.DataFrame, y: pd.Series | None = None) -> pd.DataFrame:
    """``step.fit(x, y).transform(x)``."""
    return step.fit(x, y).transform(x)
