"""The libsvm iteration cap on svm / kernel_svm (docs/DEVIATIONS.md DEV-30)."""

from __future__ import annotations

import numpy as np
import pytest
from sklearn.svm import SVC

from apt_ids.models import ModelConfig, create
from apt_ids.models.svc import LIBSVM_MAX_ITER, CappedSvc, SvcNotConverged, not_converged_reason


def _data(n: int = 300, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.RandomState(seed)
    x = rng.randn(n, 4)
    y = ((x[:, 0] + 0.5 * rng.randn(n)) > 0).astype(np.int64)
    return x, y


def test_the_cap_is_one_hundred_million_and_the_rest_of_the_registered_model_is_untouched() -> None:
    assert LIBSVM_MAX_ITER == 10**8
    for name, kernel in (("svm", "linear"), ("kernel_svm", "rbf")):
        clf = create(name, ModelConfig(), 7)
        assert isinstance(clf, CappedSvc)
        est = clf.estimator
        assert isinstance(est, SVC)
        assert (est.kernel, est.probability, est.random_state, est.C) == (kernel, True, 7, 1.0)
        assert est.max_iter == 10**8


def test_a_converging_fit_is_identical_to_the_uncapped_model() -> None:
    x, y = _data()
    capped = create("svm", ModelConfig(), 0).fit(x, y)
    plain = SVC(kernel="linear", probability=True, random_state=0).fit(x, y)
    assert np.array_equal(capped.predict(x), plain.predict(x))
    assert np.allclose(capped.predict_proba(x), plain.predict_proba(x))


@pytest.mark.parametrize("kernel", ["linear", "rbf"])
def test_a_fit_that_reaches_the_cap_raises_with_the_standard_reason(kernel: str) -> None:
    x, y = _data()
    clf = CappedSvc(kernel, 3, max_iter=5)
    with pytest.raises(SvcNotConverged, match=r"did not converge within 5 iterations .*seed 3"):
        clf.fit(x, y)


def test_the_standard_reason_text_for_the_real_cap() -> None:
    assert not_converged_reason(LIBSVM_MAX_ITER, 0) == (
        "libsvm did not converge within 10^8 iterations (Platt scaling subset, seed 0)"
    )


def test_the_harness_records_a_capped_fit_as_not_run(monkeypatch: pytest.MonkeyPatch) -> None:
    from apt_ids.bench import harness
    from apt_ids.models import registry

    spec = registry.REGISTRY["svm"]
    monkeypatch.setitem(
        registry.REGISTRY,
        "svm",
        registry.ModelSpec(
            "svm",
            spec.backend,
            spec.paper_model,
            lambda cfg, seed: CappedSvc("linear", seed, cfg.forbidden_columns, max_iter=5),
        ),
    )
    x, y = _data()
    import pandas as pd

    xf, yf = pd.DataFrame(x, columns=list("abcd")), pd.Series(y)
    out = harness._run_model("svm", ModelConfig(), 0, xf, yf, xf, yf)
    assert out.metrics is None and out.error is not None
    assert out.error.startswith("SvcNotConverged: libsvm did not converge within 5 iterations")
