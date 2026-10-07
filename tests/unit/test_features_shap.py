"""TreeExplainer wrapper: additivity in the native output space, space labels (DEV-36)."""

from __future__ import annotations

import numpy as np
import pytest
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

from apt_ids.features import shap_importance as si


def _data(n: int = 300) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.RandomState(0)
    x = rng.randn(n, 4)
    y = ((x[:, 0] + 0.5 * x[:, 1] + 0.3 * rng.randn(n)) > 0).astype(np.int64)
    return x, y


NAMES = ("a", "b", "c", "d")


def test_output_space_labels_and_unknown_model() -> None:
    assert si.output_space("random_forest") == "probability"
    assert si.output_space("xgboost") == "log_odds"
    assert "probability" in si.SPACE_LABELS["probability"]
    assert "log-odds" in si.SPACE_LABELS["log_odds"]
    with pytest.raises(KeyError, match="no TreeExplainer space"):
        si.output_space("knn")
    assert "not additive" in si.HYBRID_NOTE


def test_random_forest_shap_reproduces_the_probability_within_tolerance() -> None:
    x, y = _data()
    rf = RandomForestClassifier(n_estimators=20, max_depth=4, random_state=0).fit(x, y)
    expl = si.explain_tree(rf, x[:60], NAMES, "probability")
    assert expl.values.shape == (60, 4) and expl.space == "probability"
    out = si.native_output(rf, x[:60], "probability")
    assert np.allclose(out, rf.predict_proba(x[:60])[:, 1])
    err, ok = si.additive(expl, out)
    assert ok and err <= si.ADDITIVITY_TOLERANCE["probability"]
    assert 0.0 < expl.expected_value < 1.0  # a base probability


def test_xgboost_shap_reproduces_the_log_odds_margin_within_tolerance() -> None:
    x, y = _data()
    xg = XGBClassifier(n_estimators=20, max_depth=3, random_state=0, n_jobs=1).fit(x, y)
    expl = si.explain_tree(xg, x[:60], NAMES, "log_odds")
    out = si.native_output(xg, x[:60], "log_odds")
    err, ok = si.additive(expl, out)
    assert ok and err <= si.ADDITIVITY_TOLERANCE["log_odds"]
    # the margin is NOT a probability: summing it against the probability space must not hold
    proba = si.native_output(xg, x[:60], "probability")
    assert si.additivity_error(expl, proba) > 1e-2


def test_models_are_in_different_spaces_so_their_shap_is_not_additive() -> None:
    x, y = _data()
    rf = RandomForestClassifier(n_estimators=10, max_depth=3, random_state=0).fit(x, y)
    xg = XGBClassifier(n_estimators=10, max_depth=3, random_state=0, n_jobs=1).fit(x, y)
    e_rf = si.explain_tree(rf, x[:40], NAMES, "probability")
    e_xg = si.explain_tree(xg, x[:40], NAMES, "log_odds")
    avg_proba = (rf.predict_proba(x[:40])[:, 1] + xg.predict_proba(x[:40])[:, 1]) / 2
    summed = si.TreeExplanation(
        e_rf.values + e_xg.values, e_rf.expected_value + e_xg.expected_value, "probability", NAMES
    )
    assert si.additivity_error(summed, avg_proba) > 1e-2  # why the two are never added


def test_additivity_error_detects_a_wrong_output_and_checks_shapes() -> None:
    x, y = _data()
    rf = RandomForestClassifier(n_estimators=5, max_depth=3, random_state=0).fit(x, y)
    expl = si.explain_tree(rf, x[:10], NAMES, "probability")
    out = si.native_output(rf, x[:10], "probability")
    assert si.additivity_error(expl, out + 0.01) == pytest.approx(0.01, abs=1e-6)
    assert not si.additive(expl, out + 0.01)[1]
    with pytest.raises(ValueError, match="model_output"):
        si.additivity_error(expl, out[:5])


def test_explain_tree_rejects_inconsistent_input() -> None:
    x, y = _data()
    rf = RandomForestClassifier(n_estimators=5, max_depth=3, random_state=0).fit(x, y)
    with pytest.raises(ValueError, match="feature names"):
        si.explain_tree(rf, x[:5], ("a", "b"), "probability")
    with pytest.raises(ValueError):
        si.explain_tree(rf, x[:0], NAMES, "probability")
