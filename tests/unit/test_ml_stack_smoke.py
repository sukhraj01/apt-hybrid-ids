"""M5 depends on RandomForest + XGBoost + SHAP working together in one environment."""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier


def test_rf_xgb_shap_stack() -> None:
    import shap

    rng = np.random.default_rng(0)
    X = rng.normal(size=(120, 4))
    y = (X[:, 0] + 0.5 * X[:, 1] > 0).astype(int)

    rf = RandomForestClassifier(n_estimators=3, random_state=0).fit(X, y)
    xgb = XGBClassifier(n_estimators=3, random_state=0).fit(X, y)

    assert rf.predict(X).shape == (120,)
    assert xgb.predict(X).shape == (120,)
    assert set(np.unique(xgb.predict(X))) <= {0, 1}

    values = shap.TreeExplainer(xgb).shap_values(X[:10])
    assert np.asarray(values).shape == (10, 4)
