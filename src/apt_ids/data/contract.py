"""The shared loader return contract (docs/ARCHITECTURE.md ``data/``)."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


class LoaderError(ValueError):
    """A raw file or a loader argument is malformed; the message says where and why."""


@dataclass(frozen=True)
class LoadedDataset:
    """What every dataset loader returns: stage S0 (never sampled), in original row order.

    ``label_column`` holds the paper's binary label (0 = benign, 1 = any attack).
    ``category_column`` holds the finer class used only for stratification and reporting.
    ``raw_label_column`` (optional) holds the dataset's own attack-type string.
    ``metadata_columns`` name provenance columns such as ``source_file``: never features, never
    part of a row-dedupe key, never seen by any model (DEV-18 Amendment, decision 2).
    ``natural_positive_rate`` is computed from ``frame`` itself, never assumed from the paper;
    it is the prior that ``honest_mode``'s PR-AUC is judged against (DEV-14).
    """

    frame: pd.DataFrame
    label_column: str
    category_column: str
    natural_positive_rate: float
    raw_label_column: str | None = None
    metadata_columns: tuple[str, ...] = ()

    def feature_columns(self) -> list[str]:
        """The one way to get the model's feature list, in frame order.

        Excludes the binary label, the category, the raw attack-type label and every metadata
        column. Downstream code must use this rather than ad-hoc column lists.
        """
        excluded = {self.label_column, self.category_column, *self.metadata_columns}
        if self.raw_label_column is not None:
            excluded.add(self.raw_label_column)
        return [c for c in self.frame.columns if c not in excluded]
