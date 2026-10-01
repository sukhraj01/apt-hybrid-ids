"""The shared loader return contract (docs/ARCHITECTURE.md ``data/``)."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


class LoaderError(ValueError):
    """A raw file or a loader argument is malformed; the message says where and why."""


@dataclass(frozen=True)
class LoadedDataset:
    """What every dataset loader returns.

    ``label_column`` holds the paper's binary label (0 = benign, 1 = any attack).
    ``category_column`` holds the finer class used only for stratification and reporting.
    ``natural_positive_rate`` is computed from ``frame`` itself, never assumed from the paper;
    it is the prior that ``honest_mode``'s PR-AUC is judged against (DEV-14).
    """

    frame: pd.DataFrame
    label_column: str
    category_column: str
    natural_positive_rate: float
