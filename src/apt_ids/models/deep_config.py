"""The DL baselines' values in one place (docs/DEVIATIONS.md DEV-26). Torch-free on purpose, so the
registry and the run config can name them without importing PyTorch."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DeepConfig:
    """The DL baselines' values. ``epochs`` and ``validation_fraction`` come from the paper (§5.1);
    the rest are documented defaults (DEV-26)."""

    epochs: int = 200  # paper §5.1
    validation_fraction: float = 0.2  # paper §5.1: 80:20 inside the training part
    learning_rate: float = 1e-3  # Adam default; paper under-specifies
    batch_size: int = 256  # keeps 200 epochs on ~60k rows to minutes on CPU; paper under-specifies
    ann_hidden: tuple[int, ...] = (32,)  # one hidden layer: the "shallow" network
    mlp_hidden: tuple[int, ...] = (64, 32)  # two hidden layers: the "multi-layer" network
    cnn_channels: tuple[int, int] = (16, 32)  # smallest two-layer 1-D CNN
    cnn_kernel: int = 3
    cnn_dense: int = 32


DEEP_DEFAULTS = DeepConfig()
