"""The libsvm-based SVC models with a hard iteration cap (docs/DEVIATIONS.md DEV-30).

``svm`` (linear) and ``kernel_svm`` (rbf) are ``SVC(probability=True)``: libsvm fits Platt scaling
on five random 80 % subsets before the final fit, and on some data/seed combinations one subset
never converges (UNSW-NB15 arm U fold 0, seed 0: no result after hours). Every fit therefore
runs with ``max_iter = LIBSVM_MAX_ITER``; a fit that reaches the cap raises
:class:`SvcNotConverged`, which the harness records as NOT RUN for that cell. Nothing else about
the model changes (kernel, C, ``probability``, ``random_state`` and the data are untouched), and
a fit that converges below the cap is identical to one without a cap.

The cap is a round number chosen from the arm U seed-0 replay: far above the ~342,000 iterations a
converged fit needs and far below the runaway; it was not tuned on any result.
"""

from __future__ import annotations

import warnings
from collections.abc import Collection
from typing import Self

from sklearn.exceptions import ConvergenceWarning
from sklearn.svm import SVC

from apt_ids.models.base import EstimatorClassifier, FeatureInput, LabelInput

LIBSVM_MAX_ITER = 10**8


def not_converged_reason(max_iter: int, seed: int) -> str:
    """The standard NOT RUN reason (DEV-30); the real cap is written ``10^8``."""
    limit = "10^8" if max_iter == LIBSVM_MAX_ITER else str(max_iter)
    return f"libsvm did not converge within {limit} iterations (Platt scaling subset, seed {seed})"


class SvcNotConverged(RuntimeError):
    """libsvm hit ``LIBSVM_MAX_ITER`` before converging: the cell is NOT RUN."""


class CappedSvc(EstimatorClassifier):
    """``SVC(probability=True, max_iter=LIBSVM_MAX_ITER)`` that refuses an unconverged fit."""

    def __init__(
        self,
        kernel: str,
        seed: int,
        forbidden_columns: Collection[str] = (),
        max_iter: int = LIBSVM_MAX_ITER,
    ) -> None:
        super().__init__(
            SVC(kernel=kernel, probability=True, random_state=seed, max_iter=max_iter),
            forbidden_columns,
        )
        self._seed = seed
        self._max_iter = max_iter

    def fit(self, x: FeatureInput, y: LabelInput) -> Self:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            super().fit(x, y)
        for w in caught:  # re-emit everything that is not the cap warning
            if not issubclass(w.category, ConvergenceWarning):
                warnings.warn_explicit(w.message, w.category, w.filename, w.lineno)
        capped = any(issubclass(w.category, ConvergenceWarning) for w in caught)
        n_iter = getattr(self.estimator, "n_iter_", [0])
        if capped or int(max(n_iter)) >= self._max_iter:
            raise SvcNotConverged(not_converged_reason(self._max_iter, self._seed))
        return self
