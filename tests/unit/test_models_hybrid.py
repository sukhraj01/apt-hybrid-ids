"""Algorithm 1 hyperparameters and the F1 pin: combo's OR rule vs the probability mean."""

from __future__ import annotations

from importlib.metadata import version
from typing import Any

import numpy as np
import pytest

from apt_ids.models import HybridCombo, HybridProbaAvg, create
from apt_ids.models.hybrid import make_hybrid_base_models


def make_problem(n: int = 300, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.RandomState(seed)
    x = rng.randn(n, 5)
    y = (x[:, 0] + 0.5 * rng.randn(n) > 0).astype(np.int64)
    return x, y


class Stub:
    """A base model with a fixed hard label and attack probability for every row."""

    def __init__(self, label: int, p_attack: float) -> None:
        self.label = label
        self.p_attack = p_attack

    def fit(self, x: Any, y: Any) -> Stub:
        return self

    def predict(self, x: Any) -> np.ndarray:
        return np.full(len(x), self.label)

    def predict_proba(self, x: Any) -> np.ndarray:
        return np.tile([1.0 - self.p_attack, self.p_attack], (len(x), 1))


def test_combo_version_is_the_pinned_one() -> None:
    assert version("combo") == "0.1.3"


def test_algorithm_1_hyperparameters_on_the_base_models() -> None:
    rf, xgb = make_hybrid_base_models(seed=7)
    assert rf.n_estimators == 100 and rf.max_depth == 4 and rf.random_state == 7
    assert xgb.n_estimators == 100 and xgb.max_depth == 4 and xgb.random_state == 7
    assert xgb.learning_rate == 1.0
    for variant in (HybridCombo(seed=7), HybridProbaAvg(seed=7)):
        rf2, xgb2 = variant.base_models
        assert type(rf2).__name__ == "RandomForestClassifier"
        assert type(xgb2).__name__ == "XGBClassifier"
        assert rf2.n_estimators == xgb2.n_estimators == 100
        assert rf2.max_depth == xgb2.max_depth == 4
        assert xgb2.learning_rate == 1.0


def test_hybrid_combo_is_the_combo_aggregator_with_average_and_threshold_half() -> None:
    agg = HybridCombo(seed=0).aggregator
    assert type(agg).__module__ == "combo.models.classifier_comb"
    assert type(agg).__name__ == "SimpleClassifierAggregator"
    assert agg.method == "average"
    assert agg.threshold == 0.5


def test_f1_pin_combo_predict_is_an_or_rule_on_real_models() -> None:
    """combo 0.1.3: predict() == rf.predict | xgb.predict on rows where the two models disagree."""
    x, y = make_problem()
    hybrid = HybridCombo(seed=0).fit(x, y)
    rf, xgb = hybrid.base_models
    rf_pred, xgb_pred = rf.predict(x), xgb.predict(x)
    assert (rf_pred != xgb_pred).sum() > 0, "the case must contain disagreements"
    assert np.array_equal(hybrid.predict(x), rf_pred | xgb_pred)
    soft = (rf.predict_proba(x) + xgb.predict_proba(x)) / 2
    assert np.allclose(hybrid.predict_proba(x), soft)


def test_f1_pin_disagreement_case_or_rule_vs_probability_mean() -> None:
    """RF says attack at p=.55, XGB says benign at p=.10: OR -> attack, mean .325 -> benign."""
    x = np.zeros((4, 2))
    y = np.array([0, 1, 0, 1])
    stubs = (Stub(label=1, p_attack=0.55), Stub(label=0, p_attack=0.10))
    combo = HybridCombo(seed=0, base_models=stubs).fit(x, y)
    mean = HybridProbaAvg(seed=0, base_models=stubs).fit(x, y)
    assert combo.predict(x).tolist() == [1, 1, 1, 1]
    assert mean.predict(x).tolist() == [0, 0, 0, 0]
    assert np.allclose(mean.predict_proba(x)[:, 1], 0.325)
    # combo's own predict_proba is the soft mean, so predict() and predict_proba() disagree
    assert np.allclose(combo.predict_proba(x)[:, 1], 0.325)
    # both models agree -> both variants agree
    both = (Stub(label=1, p_attack=0.9), Stub(label=1, p_attack=0.8))
    assert HybridCombo(seed=0, base_models=both).fit(x, y).predict(x).tolist() == [1] * 4
    assert HybridProbaAvg(seed=0, base_models=both).fit(x, y).predict(x).tolist() == [1] * 4


def test_threshold_is_inclusive_at_half() -> None:
    x = np.zeros((2, 2))
    y = np.array([0, 1])
    stubs = (Stub(label=1, p_attack=0.5), Stub(label=0, p_attack=0.5))
    assert HybridProbaAvg(seed=0, base_models=stubs).fit(x, y).predict(x).tolist() == [1, 1]


@pytest.mark.parametrize("name", ["hybrid_combo", "hybrid_proba_avg"])
def test_registry_builds_the_variants(name: str) -> None:
    model = create(name, None, 0)
    assert isinstance(model, HybridCombo if name == "hybrid_combo" else HybridProbaAvg)
