"""Classifiers: the 14 paper models plus the honest hybrid variant (docs/ARCHITECTURE.md)."""

from apt_ids.models.base import Classifier, EstimatorClassifier, InputGuard, ModelInputError
from apt_ids.models.hybrid import HybridCombo, HybridProbaAvg
from apt_ids.models.registry import PAPER_MODEL_NAMES, REGISTRY, ModelConfig, ModelSpec, create

__all__ = [
    "PAPER_MODEL_NAMES",
    "REGISTRY",
    "Classifier",
    "EstimatorClassifier",
    "HybridCombo",
    "HybridProbaAvg",
    "InputGuard",
    "ModelConfig",
    "ModelInputError",
    "ModelSpec",
    "create",
]
