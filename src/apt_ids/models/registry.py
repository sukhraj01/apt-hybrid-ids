"""Model registry: name -> factory(config, seed) for the 14 paper models plus ``hybrid_proba_avg``.

Implements paper Fig. 1, "Build classifiers" stage (docs/ALGORITHMS.md; DEV-05, DEV-26, DEV-27).

Hyperparameters. The paper gives none for the ten baselines (docs/PAPER_NOTES.md §3.3 [GAP]), so
each uses the **library default** (scikit-learn 1.9 / xgboost 3.4, versions pinned in
``constraints.txt``) plus ``random_state`` = the seed, with two exceptions that the names force:

* ``svm`` is ``SVC(kernel="linear")`` and ``kernel_svm`` is ``SVC(kernel="rbf")`` (the library
  default kernel). Both set ``probability=True`` so ``predict_proba`` exists (Platt scaling), and
  both run with ``max_iter`` = 10^8: a fit that reaches the cap is NOT RUN (``models/svc.py``,
  DEV-30).
* ``naive_bayes`` is ``GaussianNB`` (the inputs are continuous, standardised columns).

Hybrids take Algorithm 1's values (``models/hybrid.py``); the DL baselines take ``DeepConfig``
(``models/deep.py``). Nothing is tuned.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from sklearn.ensemble import AdaBoostClassifier, GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from apt_ids.models.base import Classifier, EstimatorClassifier
from apt_ids.models.deep_config import DEEP_DEFAULTS, DeepConfig
from apt_ids.models.hybrid import HybridCombo, HybridProbaAvg
from apt_ids.models.svc import CappedSvc

_DL_HINT = 'the DL baselines need PyTorch: pip install -e ".[dl]"'


@dataclass(frozen=True)
class ModelConfig:
    """Run-level model settings. ``forbidden_columns`` are the metadata and label column names the
    caller's dataset declares; a features frame carrying one is rejected (``InputGuard``)."""

    n_jobs: int = 1
    forbidden_columns: tuple[str, ...] = ()
    deep: DeepConfig = DEEP_DEFAULTS


Factory = Callable[[ModelConfig, int], Classifier]


@dataclass(frozen=True)
class ModelSpec:
    name: str
    backend: str
    paper_model: bool
    factory: Factory


def _est(build: Callable[[int, int], object]) -> Factory:
    def make(cfg: ModelConfig, seed: int) -> Classifier:
        return EstimatorClassifier(build(seed, cfg.n_jobs), cfg.forbidden_columns)

    return make


def _svc(kernel: str) -> Factory:
    def make(cfg: ModelConfig, seed: int) -> Classifier:
        return CappedSvc(kernel, seed, cfg.forbidden_columns)

    return make


def _deep(kind: str) -> Factory:
    def make(cfg: ModelConfig, seed: int) -> Classifier:
        try:
            from apt_ids.models import deep
        except ImportError as exc:
            raise ImportError(_DL_HINT) from exc
        return deep.DeepClassifier(kind, seed, cfg.deep, cfg.forbidden_columns)

    return make


def _hybrid_combo(cfg: ModelConfig, seed: int) -> Classifier:
    return HybridCombo(seed, cfg.n_jobs, cfg.forbidden_columns)


def _hybrid_proba_avg(cfg: ModelConfig, seed: int) -> Classifier:
    return HybridProbaAvg(seed, cfg.n_jobs, cfg.forbidden_columns)


_SPECS: tuple[ModelSpec, ...] = (
    ModelSpec("knn", "scikit-learn", True, _est(lambda s, j: KNeighborsClassifier(n_jobs=j))),
    ModelSpec(
        "decision_tree",
        "scikit-learn",
        True,
        _est(lambda s, j: DecisionTreeClassifier(random_state=s)),
    ),
    ModelSpec(
        "svm",
        "scikit-learn",
        True,
        _svc("linear"),
    ),
    ModelSpec(
        "random_forest",
        "scikit-learn",
        True,
        _est(lambda s, j: RandomForestClassifier(random_state=s, n_jobs=j)),
    ),
    ModelSpec(
        "xgboost", "xgboost", True, _est(lambda s, j: XGBClassifier(random_state=s, n_jobs=j))
    ),
    ModelSpec(
        "gradient_boosting",
        "scikit-learn",
        True,
        _est(lambda s, j: GradientBoostingClassifier(random_state=s)),
    ),
    ModelSpec(
        "kernel_svm",
        "scikit-learn",
        True,
        _svc("rbf"),
    ),
    ModelSpec(
        "adaboost", "scikit-learn", True, _est(lambda s, j: AdaBoostClassifier(random_state=s))
    ),
    ModelSpec("naive_bayes", "scikit-learn", True, _est(lambda s, j: GaussianNB())),
    ModelSpec(
        "logistic_regression",
        "scikit-learn",
        True,
        _est(lambda s, j: LogisticRegression(random_state=s)),
    ),
    ModelSpec("hybrid_combo", "combo 0.1.3 + scikit-learn + xgboost", True, _hybrid_combo),
    ModelSpec("cnn", "pytorch", True, _deep("cnn")),
    ModelSpec("ann", "pytorch", True, _deep("ann")),
    ModelSpec("mlp", "pytorch", True, _deep("mlp")),
    ModelSpec("hybrid_proba_avg", "scikit-learn + xgboost", False, _hybrid_proba_avg),
)

REGISTRY: Mapping[str, ModelSpec] = {s.name: s for s in _SPECS}
PAPER_MODEL_NAMES: tuple[str, ...] = tuple(s.name for s in _SPECS if s.paper_model)


def create(name: str, config: ModelConfig | None, seed: int) -> Classifier:
    """Build the model ``name`` for ``seed``. Raises ``KeyError`` listing the valid names."""
    if name not in REGISTRY:
        raise KeyError(f"unknown model {name!r}; registered: {sorted(REGISTRY)}")
    return REGISTRY[name].factory(config or ModelConfig(), seed)
