"""Registry and per-model contract tests on a tiny synthetic binary problem (no real data)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from apt_ids.models import (
    PAPER_MODEL_NAMES,
    REGISTRY,
    ModelConfig,
    ModelInputError,
    create,
)
from apt_ids.models.deep_config import DeepConfig

FAST = ModelConfig(deep=DeepConfig(epochs=3, batch_size=32))

PAPER_14 = {
    "knn",
    "decision_tree",
    "svm",
    "random_forest",
    "xgboost",
    "gradient_boosting",
    "kernel_svm",
    "adaboost",
    "naive_bayes",
    "logistic_regression",
    "hybrid_combo",
    "cnn",
    "ann",
    "mlp",
}


def make_problem(n: int = 240, d: int = 6, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.RandomState(seed)
    x = rng.randn(n, d)
    y = (x[:, 0] + 0.5 * x[:, 1] + 0.3 * rng.randn(n) > 0).astype(np.int64)
    return x, y


def test_registry_holds_the_14_paper_models_plus_the_honest_hybrid() -> None:
    assert set(PAPER_MODEL_NAMES) == PAPER_14
    assert len(PAPER_MODEL_NAMES) == 14
    assert set(REGISTRY) == PAPER_14 | {"hybrid_proba_avg"}
    assert REGISTRY["hybrid_proba_avg"].paper_model is False
    assert all(spec.backend for spec in REGISTRY.values())


def test_unknown_model_name_lists_the_registered_names() -> None:
    with pytest.raises(KeyError, match="registered"):
        create("nope", None, 0)


@pytest.mark.parametrize("name", sorted(REGISTRY))
def test_every_model_fits_and_predicts_binary_labels(name: str) -> None:
    x, y = make_problem()
    model = create(name, FAST, seed=1).fit(x[:180], y[:180])
    pred = model.predict(x[180:])
    proba = model.predict_proba(x[180:])
    assert pred.shape == (60,)
    assert set(np.unique(pred)) <= {0, 1}
    assert proba.shape == (60, 2)
    assert np.all((proba >= 0) & (proba <= 1))
    assert np.allclose(proba.sum(axis=1), 1.0, atol=1e-6)


@pytest.mark.parametrize("name", sorted(REGISTRY))
def test_same_seed_gives_identical_output(name: str) -> None:
    x, y = make_problem()
    a = create(name, FAST, seed=3).fit(x[:180], y[:180]).predict_proba(x[180:])
    b = create(name, FAST, seed=3).fit(x[:180], y[:180]).predict_proba(x[180:])
    assert np.array_equal(a, b)


@pytest.mark.parametrize("name", ["decision_tree", "random_forest", "mlp", "hybrid_proba_avg"])
def test_different_seed_changes_a_stochastic_model(name: str) -> None:
    x, y = make_problem()
    a = create(name, FAST, seed=1).fit(x[:180], y[:180]).predict_proba(x[180:])
    b = create(name, FAST, seed=2).fit(x[:180], y[:180]).predict_proba(x[180:])
    assert not np.array_equal(a, b)


def test_svm_and_kernel_svm_differ_in_kernel() -> None:
    svm = create("svm", None, 0)
    ksvm = create("kernel_svm", None, 0)
    assert svm.estimator.kernel == "linear"  # type: ignore[attr-defined]
    assert ksvm.estimator.kernel == "rbf"  # type: ignore[attr-defined]


@pytest.mark.parametrize("name", sorted(REGISTRY))
def test_models_reject_non_numeric_and_forbidden_columns(name: str) -> None:
    x, y = make_problem(n=60)
    frame = pd.DataFrame(x, columns=[f"f{i}" for i in range(x.shape[1])])
    cfg = ModelConfig(forbidden_columns=("source_file", "label"), deep=DeepConfig(epochs=1))
    # a string metadata column is not numeric
    with pytest.raises(ModelInputError, match="non-numeric"):
        create(name, cfg, 0).fit(frame.assign(extra=["a"] * 60), y)
    # a numeric column the caller declared metadata/label is refused by name, even though numeric
    with pytest.raises(ModelInputError, match="forbidden"):
        create(name, cfg, 0).fit(frame.assign(label=y), y)
    with pytest.raises(ModelInputError, match="forbidden"):
        create(name, cfg, 0).fit(frame.assign(source_file=0), y)


@pytest.mark.parametrize("name", ["random_forest", "hybrid_combo", "mlp"])
def test_predict_rejects_columns_that_differ_from_fit(name: str) -> None:
    x, y = make_problem(n=60)
    cols = [f"f{i}" for i in range(x.shape[1])]
    cfg = ModelConfig(deep=DeepConfig(epochs=1))
    model = create(name, cfg, 0).fit(pd.DataFrame(x, columns=cols), y)
    swapped = pd.DataFrame(x, columns=cols[::-1])
    with pytest.raises(ModelInputError, match="columns differ"):
        model.predict(swapped)
    with pytest.raises(ModelInputError, match="features"):
        model.predict(x[:, :3])


@pytest.mark.parametrize(
    "bad_y",
    [np.array([0, 1, 2] * 20), np.zeros(60, dtype=np.int64), np.array(["a", "b"] * 30)],
)
def test_fit_rejects_bad_labels(bad_y: np.ndarray) -> None:
    x, _ = make_problem(n=60)
    with pytest.raises(ModelInputError):
        create("random_forest", None, 0).fit(x, bad_y)


def test_fit_rejects_non_finite_features() -> None:
    x, y = make_problem(n=60)
    x[3, 2] = np.nan
    with pytest.raises(ModelInputError, match="NaN"):
        create("knn", None, 0).fit(x, y)


def test_predict_before_fit_raises() -> None:
    with pytest.raises(ModelInputError, match="before fit"):
        create("knn", None, 0).predict(make_problem()[0])
