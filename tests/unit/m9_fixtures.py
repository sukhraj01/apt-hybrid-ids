"""Synthetic CIC-IDS2017-like frame, spec and spy model shared by the M9 tests (DEV-38)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any, Self

import numpy as np
import pandas as pd

from apt_ids.bench import crossday as cd
from apt_ids.models.base import FeatureInput, FloatMatrix, IntVector, LabelInput

ROOT = Path(__file__).resolve().parents[2]
PORT = "Destination Port"
# family -> days it occurs on
FAMILIES = {
    "Benign": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
    "FTP": ["Tuesday"],
    "DoS": ["Wednesday"],
    "Web": ["Thursday"],
    "Bot": ["Friday"],
}


def make_frame(n_per_cell: int = 60, seed: int = 0) -> cd.CrossDayFrame:
    """Five features: f0 / f1 carry the label everywhere, ``leak`` only on Thursday / Friday."""
    rng = np.random.default_rng(seed)
    rows: list[dict[str, Any]] = []
    for fam, days in FAMILIES.items():
        for day in days:
            for _ in range(n_per_cell):
                attack = int(fam != "Benign")
                late = day in ("Thursday", "Friday")
                rows.append(
                    {
                        "f0": rng.normal(2.0 * attack, 1.0),
                        "f1": rng.normal(1.5 * attack, 1.0),
                        "f2": rng.normal(0.0, 1.0),
                        "leak": float(attack) + rng.normal(0, 0.01) if late else rng.normal(),
                        PORT: float(rng.integers(0, 1000)) + 5000.0 * attack,
                        "_y": attack,
                        "_fam": fam,
                        "_day": day,
                    }
                )
    df = pd.DataFrame(rows).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    x = df[["f0", "f1", "f2", "leak", PORT]]
    return cd.CrossDayFrame(
        x=x,
        y=df["_y"].to_numpy(dtype=np.int64),
        family=df["_fam"].to_numpy(dtype=str),
        day=df["_day"].to_numpy(dtype=str),
        cleaning={"rows_loaded": len(df), "rows_cleaned": len(df)},
    )


def make_spec(**overrides: Any) -> cd.CrossDaySpec:
    spec = cd.load_crossday_spec(ROOT / "configs" / "m9_crossday.yaml", ROOT)
    return replace(spec, mi_k=2, mi_sample_size=150, references=("decision_tree",), **overrides)


class SpyModel:
    """A deterministic score from feature 0 of the matrix it is handed; records every call."""

    instances: list[SpyModel] = []

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self.fit_x: pd.DataFrame | None = None
        self.fit_y: np.ndarray[Any, Any] | None = None
        self.calls: list[pd.DataFrame] = []
        SpyModel.instances.append(self)

    def fit(self, x: FeatureInput, y: LabelInput) -> Self:
        assert isinstance(x, pd.DataFrame)
        self.fit_x, self.fit_y = x.copy(), np.asarray(y)
        return self

    def _score(self, x: FeatureInput) -> np.ndarray[Any, Any]:
        assert isinstance(x, pd.DataFrame)
        self.calls.append(x.copy())
        first = x.iloc[:, 0].to_numpy(dtype=float)
        return np.asarray(1.0 / (1.0 + np.exp(-first)))

    def predict_proba(self, x: FeatureInput) -> FloatMatrix:
        p = self._score(x)
        return np.column_stack([1.0 - p, p])

    def predict(self, x: FeatureInput) -> IntVector:
        return (self._score(x) >= 0.5).astype(np.int64)


def spy_build(kind: str, seed: int, n_jobs: int, n_neg: int, n_pos: int) -> SpyModel:
    return SpyModel(kind)
