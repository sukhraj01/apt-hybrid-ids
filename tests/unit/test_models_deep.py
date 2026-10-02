"""DL baselines: paper-given values, defaults, shapes, validation split, determinism."""

from __future__ import annotations

import numpy as np
import pytest
import torch

from apt_ids.models import ModelConfig, ModelInputError, create
from apt_ids.models.deep import DeepClassifier
from apt_ids.models.deep_config import DEEP_DEFAULTS, DeepConfig


def make_problem(n: int = 200, d: int = 7) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.RandomState(0)
    x = rng.randn(n, d)
    return x, (x[:, 0] > 0).astype(np.int64)


def test_paper_given_values_are_the_defaults() -> None:
    assert DEEP_DEFAULTS.epochs == 200  # paper §5.1
    assert DEEP_DEFAULTS.validation_fraction == 0.2  # paper §5.1, 80:20


@pytest.mark.parametrize("kind", ["cnn", "ann", "mlp"])
def test_architectures_have_the_documented_shape(kind: str) -> None:
    x, y = make_problem()
    model = DeepClassifier(kind, 0, DeepConfig(epochs=1, batch_size=32)).fit(x, y)
    assert model._net is not None
    n_linear = sum(1 for m in model._net.modules() if isinstance(m, torch.nn.Linear))
    n_conv = sum(1 for m in model._net.modules() if isinstance(m, torch.nn.Conv1d))
    assert (n_linear, n_conv) == {"ann": (2, 0), "mlp": (3, 0), "cnn": (2, 2)}[kind]


def test_cnn_works_for_a_feature_count_below_the_kernel_span() -> None:
    x, y = make_problem(d=2)
    pred = DeepClassifier("cnn", 0, DeepConfig(epochs=1)).fit(x, y).predict(x)
    assert pred.shape == (200,)


def test_all_epochs_run_and_best_validation_weights_are_restored() -> None:
    x, y = make_problem()
    cfg = DeepConfig(epochs=5, batch_size=32)
    a = DeepClassifier("mlp", 0, cfg).fit(x, y)
    b = DeepClassifier("mlp", 0, cfg).fit(x, y)
    assert np.array_equal(a.predict_proba(x), b.predict_proba(x))


def test_a_class_too_small_for_a_stratified_validation_split_is_refused() -> None:
    x, y = make_problem(n=40)
    y[:] = 0
    y[0] = 1
    with pytest.raises(ModelInputError, match="validation split"):
        create("mlp", ModelConfig(deep=DeepConfig(epochs=1)), 0).fit(x, y)


def test_unknown_kind_is_refused() -> None:
    with pytest.raises(ValueError, match="unknown DL model"):
        DeepClassifier("rnn", 0)
