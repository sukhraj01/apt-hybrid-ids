"""The three deep-learning baselines (CNN, ANN, MLP) of Tables 7-10, in PyTorch on the CPU.

Implements paper Fig. 1, "Build classifiers" stage, the DL models of §5.1 (docs/DEVIATIONS.md
DEV-26, DEV-05, DEV-06). Our own measurements, never a reproduction of the paper's DL rows.

The paper gives only the number of epochs (200) and an 80:20 training/validation split inside the
training part; every other value below is a documented default ("paper under-specifies", DEV-26)
and lives in ``DeepConfig`` / ``DEEP_DEFAULTS`` (``models/deep_config.py``, torch-free). Identical
across datasets: only the input width differs. No architecture search, no tuning against the
paper's numbers.

The validation split is taken inside ``fit`` from the rows ``fit`` receives (stratified, seeded),
so test rows never reach it. All ``epochs`` run; the weights of the epoch with the lowest
validation loss are restored at the end.
"""

from __future__ import annotations

import copy
from collections.abc import Collection
from typing import Self

import numpy as np
import torch
from sklearn.model_selection import train_test_split
from torch import nn

from apt_ids.models.base import (
    FeatureInput,
    FloatMatrix,
    InputGuard,
    IntVector,
    LabelInput,
    ModelInputError,
)
from apt_ids.models.deep_config import DEEP_DEFAULTS, DeepConfig

_EVAL_BATCH = 4096

# One intra-op thread. With xgboost imported first, a multi-threaded torch segfaults on macOS
# arm64 (two OpenMP runtimes in one process: xgboost's and torch's libomp; reproduced in session
# 21). One thread also keeps the float reductions in a fixed order, so seeded runs repeat exactly,
# and these networks are too small for threading to matter (DEV-26).
torch.set_num_threads(1)


def _mlp(n_features: int, hidden: tuple[int, ...]) -> nn.Module:
    layers: list[nn.Module] = []
    width = n_features
    for h in hidden:
        layers += [nn.Linear(width, h), nn.ReLU()]
        width = h
    layers.append(nn.Linear(width, 1))
    return nn.Sequential(*layers)


class _Cnn(nn.Module):
    """Features as a 1-channel sequence: two Conv1d layers, global max pool, dense head."""

    def __init__(self, cfg: DeepConfig) -> None:
        super().__init__()
        c1, c2 = cfg.cnn_channels
        pad = cfg.cnn_kernel // 2  # "same" padding: works for any feature count
        self.conv1 = nn.Conv1d(1, c1, cfg.cnn_kernel, padding=pad)
        self.conv2 = nn.Conv1d(c1, c2, cfg.cnn_kernel, padding=pad)
        self.head = nn.Sequential(
            nn.Linear(c2, cfg.cnn_dense), nn.ReLU(), nn.Linear(cfg.cnn_dense, 1)
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = torch.relu(self.conv1(x.unsqueeze(1)))
        h = torch.relu(self.conv2(h))
        return self.head(h.amax(dim=2))  # type: ignore[no-any-return]


class DeepClassifier:
    """A seeded binary DL classifier with the ``Classifier`` protocol; ``kind`` is cnn/ann/mlp."""

    def __init__(
        self,
        kind: str,
        seed: int,
        cfg: DeepConfig = DEEP_DEFAULTS,
        forbidden_columns: Collection[str] = (),
    ) -> None:
        if kind not in ("cnn", "ann", "mlp"):
            raise ValueError(f"unknown DL model {kind!r}")
        self.kind = kind
        self.seed = seed
        self.cfg = cfg
        self._guard = InputGuard(forbidden_columns)
        self._net: nn.Module | None = None

    def _build(self, n_features: int) -> nn.Module:
        if self.kind == "cnn":
            return _Cnn(self.cfg)
        hidden = self.cfg.ann_hidden if self.kind == "ann" else self.cfg.mlp_hidden
        return _mlp(n_features, hidden)

    def fit(self, x: FeatureInput, y: LabelInput) -> Self:
        xa = self._guard.fit_x(x)
        ya = self._guard.fit_y(y, xa.shape[0])
        cfg = self.cfg
        try:
            tr, va = train_test_split(
                np.arange(len(ya)),
                test_size=cfg.validation_fraction,
                stratify=ya,
                random_state=self.seed,
            )
        except ValueError as exc:
            raise ModelInputError(f"cannot make a stratified validation split: {exc}") from exc
        torch.manual_seed(self.seed)
        gen = torch.Generator().manual_seed(self.seed)
        net = self._build(xa.shape[1])
        opt = torch.optim.Adam(net.parameters(), lr=cfg.learning_rate)
        loss_fn = nn.BCEWithLogitsLoss()
        xt = torch.from_numpy(xa.astype(np.float32))
        yt = torch.from_numpy(ya.astype(np.float32))
        x_tr, y_tr, x_va, y_va = xt[tr], yt[tr], xt[va], yt[va]
        best_loss = float("inf")
        best_state = copy.deepcopy(net.state_dict())
        for _ in range(cfg.epochs):
            net.train()
            order = torch.randperm(len(tr), generator=gen)
            for start in range(0, len(tr), cfg.batch_size):
                idx = order[start : start + cfg.batch_size]
                opt.zero_grad()
                loss_fn(net(x_tr[idx]).squeeze(1), y_tr[idx]).backward()
                opt.step()
            net.eval()
            with torch.no_grad():
                val = float(loss_fn(net(x_va).squeeze(1), y_va))
            if val < best_loss:
                best_loss = val
                best_state = copy.deepcopy(net.state_dict())
        net.load_state_dict(best_state)
        net.eval()
        self._net = net
        return self

    def predict_proba(self, x: FeatureInput) -> FloatMatrix:
        xa = self._guard.predict_x(x)
        if self._net is None:
            raise ModelInputError("predict called before fit")
        xt = torch.from_numpy(xa.astype(np.float32))
        parts: list[np.ndarray] = []
        with torch.no_grad():
            for start in range(0, len(xt), _EVAL_BATCH):
                logits = self._net(xt[start : start + _EVAL_BATCH]).squeeze(1)
                parts.append(torch.sigmoid(logits).numpy().astype(np.float64))
        p = np.concatenate(parts)
        return np.column_stack([1.0 - p, p])

    def predict(self, x: FeatureInput) -> IntVector:
        return (self.predict_proba(x)[:, 1] >= 0.5).astype(np.int64)
