"""Synthetic NSL-KDD-shaped dataset and pipeline config shared by the bench tests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from apt_ids.bench import ablation
from apt_ids.bench.ablation import AnalysisSpec, DatasetSpec
from apt_ids.bench.harness import PipelineConfig
from apt_ids.data.contract import LoadedDataset

FAST = ("decision_tree", "naive_bayes", "logistic_regression")


def make_dataset(n: int = 600, seed: int = 0) -> LoadedDataset:
    """Numeric features (f7 ~ f0), a string column, a NUMERIC metadata column, labels."""
    rng = np.random.RandomState(seed)
    x = rng.randn(n, 7)
    label = ((x[:, 0] + x[:, 1] + 0.5 * rng.randn(n)) > 1.0).astype("int64")
    frame = pd.DataFrame(x, columns=[f"f{i}" for i in range(7)])
    frame["f7"] = frame["f0"] + 1e-3 * rng.randn(n)  # Pearson > 0.90 with f0
    frame["proto"] = rng.choice(["tcp", "udp", "icmp"], size=n)
    frame["meta_num"] = rng.randn(n)  # numeric metadata: must never reach a model
    frame["source_file"] = np.where(np.arange(n) % 2 == 0, "A", "B")
    frame["raw"] = np.where(label == 1, "attack_x", "normal")
    frame["category"] = np.where(
        label == 1, np.where(rng.rand(n) < 0.5, "atk_a", "atk_b"), "normal"
    )
    frame["label"] = label
    return LoadedDataset(
        frame=frame,
        label_column="label",
        category_column="category",
        natural_positive_rate=float(label.mean()),
        raw_label_column="raw",
        metadata_columns=("source_file", "meta_num"),
    )


def config(models: tuple[str, ...] = FAST, **kw: Any) -> PipelineConfig:
    base: dict[str, Any] = {"dataset": "synthetic", "sample_frac": 1.0, "mi_k": 5}
    base.update(kw)
    return PipelineConfig(model_names=models, **base)


def make_spec(
    models: tuple[str, ...] = FAST, port: str | None = "f3", name: str = "synthetic"
) -> AnalysisSpec:
    return AnalysisSpec(
        design=ablation.DESIGN,
        datasets={name: DatasetSpec(Path("unused.yaml"), port)},
        fold_seeds=(0, 1, 2),
        models=models,
        seed_restricted={},
        single_feature_models=("decision_tree", "naive_bayes"),
    )
