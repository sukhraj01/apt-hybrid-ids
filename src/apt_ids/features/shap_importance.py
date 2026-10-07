"""SHAP for the two tree models, in each model's native output space (docs/DEVIATIONS.md DEV-36).

Implements paper §5.2 (SHAP feature importance, Figs 25-26), post-hoc only: it takes an already
fitted estimator and is called from ``bench/``, never from ``models/`` (docs/ALGORITHMS.md "Where
SHAP fits"). ``shap.TreeExplainer`` with library defaults (no background data,
``tree_path_dependent``), class 1 (the attack class). Each model is reported in its NATIVE
TreeExplainer space: probability for the random forest, log-odds margin for XGBoost. SHAP values of
two models are in different spaces and are never added, and the SHAP values of an average-of-
probabilities hybrid are not the sum of its components'. No plotting here.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
import numpy.typing as npt
import shap

FloatMatrix = npt.NDArray[np.float64]
OutputSpace = Literal["probability", "log_odds"]

# registry model name -> native TreeExplainer output space
OUTPUT_SPACES: dict[str, OutputSpace] = {"random_forest": "probability", "xgboost": "log_odds"}
SPACE_LABELS: dict[OutputSpace, str] = {
    "probability": "probability of class 1 (attack)",
    "log_odds": "log-odds (margin) of class 1 (attack)",
}
# DEV-36: largest allowed |sum(SHAP) + expected_value - model output| per space
ADDITIVITY_TOLERANCE: dict[OutputSpace, float] = {"probability": 1e-6, "log_odds": 1e-4}
HYBRID_NOTE = (
    "The average-of-probabilities hybrid's SHAP values are not additive across these two spaces: "
    "random_forest is in probability, xgboost in log-odds, and the two are shown side by side, "
    "never summed."
)


def output_space(model: str) -> OutputSpace:
    """The native space of ``model`` (a registry name); only the two tree models have one."""
    try:
        return OUTPUT_SPACES[model]
    except KeyError:
        raise KeyError(
            f"no TreeExplainer space for {model!r}; known: {sorted(OUTPUT_SPACES)}"
        ) from None


@dataclass(frozen=True)
class TreeExplanation:
    """SHAP values of class 1 for ``n`` rows, in ``space``, with the explainer's base value."""

    values: FloatMatrix  # (n_rows, n_features)
    expected_value: float
    space: OutputSpace
    feature_names: tuple[str, ...]


def native_output(estimator: Any, x: FloatMatrix, space: OutputSpace) -> FloatMatrix:
    """The model's own output on ``x`` in ``space`` (what the SHAP values must add up to)."""
    if space == "probability":
        out = np.asarray(estimator.predict_proba(x), dtype=np.float64)[:, 1]
    else:
        out = np.asarray(estimator.predict(x, output_margin=True), dtype=np.float64)
    return out


def _class1(raw: Any) -> FloatMatrix:
    """Class-1 slice of whatever shape TreeExplainer returned (list, (n, f, 2) or (n, f))."""
    if isinstance(raw, list):
        raw = raw[1]
    arr = np.asarray(raw, dtype=np.float64)
    return arr[:, :, 1] if arr.ndim == 3 else arr


def _base_value(raw: Any) -> float:
    arr = np.atleast_1d(np.asarray(raw, dtype=np.float64))
    return float(arr[1] if arr.size == 2 else arr[0])


def explain_tree(
    estimator: Any, x: FloatMatrix, feature_names: Sequence[str], space: OutputSpace
) -> TreeExplanation:
    """TreeExplainer SHAP values of the attack class for the rows of ``x``.

    Implements paper §5.2 (SHAP). ``check_additivity`` is switched off inside shap so that the
    check is ours, with the tolerance stated in :data:`ADDITIVITY_TOLERANCE` and the error logged.
    """
    if x.ndim != 2 or x.shape[0] == 0 or x.shape[1] != len(feature_names):
        raise ValueError(f"x has shape {x.shape} for {len(feature_names)} feature names")
    explainer = shap.TreeExplainer(estimator)
    values = _class1(explainer.shap_values(x, check_additivity=False))
    if values.shape != x.shape:
        raise ValueError(f"SHAP values have shape {values.shape}, expected {x.shape}")
    return TreeExplanation(
        values, _base_value(explainer.expected_value), space, tuple(feature_names)
    )


def additivity_error(explanation: TreeExplanation, model_output: FloatMatrix) -> float:
    """Largest ``|sum(SHAP) + expected_value - model_output|`` over the explained rows."""
    if model_output.shape != (explanation.values.shape[0],):
        raise ValueError(f"model_output has shape {model_output.shape}")
    recon = explanation.values.sum(axis=1) + explanation.expected_value
    return float(np.abs(recon - model_output).max())


def additive(explanation: TreeExplanation, model_output: FloatMatrix) -> tuple[float, bool]:
    """(largest additivity error, whether it is within the tolerance of the explanation's space)."""
    err = additivity_error(explanation, model_output)
    return err, err <= ADDITIVITY_TOLERANCE[explanation.space]
