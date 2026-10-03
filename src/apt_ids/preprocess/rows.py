"""Stateless row filters (stage S1 -> S2): drop NaN/inf rows, drop exact duplicates.

Implements paper §3.2 data cleaning ("deleting infinity ... and duplicate"), Fig. 1 "Data
Cleaning" stage. Every function is pure and deterministic: it returns a new frame (row order and
index labels preserved, so a caller can still trace a row to its position in S0/S1) and a
:class:`FilterReport`. Nothing is learned from the data, so these filters run BEFORE any split in
both modes (docs/ARCHITECTURE.md D2).

The module depends on ``util`` only; it takes column names as arguments, never a loader object.
Callers pass ``LoadedDataset.feature_columns()`` and ``LoadedDataset.label_column``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from apt_ids.util.logging import get_logger

_log = get_logger(__name__)


@dataclass(frozen=True)
class FilterReport:
    """What one filter did: its name, rows in, rows dropped."""

    name: str
    rows_before: int
    rows_dropped: int

    @property
    def rows_after(self) -> int:
        return self.rows_before - self.rows_dropped


@dataclass(frozen=True)
class CleanResult:
    """The cleaned frame and one report per filter, in the order the filters ran."""

    frame: pd.DataFrame
    reports: tuple[FilterReport, ...]

    def dropped(self, name: str) -> int:
        """Rows dropped by the filter called ``name`` (``KeyError`` if it did not run)."""
        for report in self.reports:
            if report.name == name:
                return report.rows_dropped
        raise KeyError(name)


def dedupe_key(feature_columns: Sequence[str], label_column: str) -> list[str]:
    """The duplicate key: the feature columns plus the binary label, nothing else.

    Metadata (``source_file``, ``Timestamp``, ``id``), the category and the raw attack-type label
    are never part of the key (DEV-18 Amendment 2, decision 5): ``source_file`` differs between
    otherwise identical cross-file duplicates, so including it would hide exactly the duplicates
    cleaning must remove. ``label_column`` must not be a feature column.
    """
    if label_column in feature_columns:
        raise ValueError(f"label column {label_column!r} is among the feature columns")
    return [*feature_columns, label_column]


def _require_columns(frame: pd.DataFrame, columns: Sequence[str], who: str) -> None:
    missing = [c for c in columns if c not in frame.columns]
    if missing:
        raise KeyError(f"{who}: columns not in frame: {missing}")


def restrict_rows(frame: pd.DataFrame, column: str, keep: Sequence[str]) -> CleanResult:
    """Keep only the rows whose ``column`` value is in ``keep`` (a fixed, data-independent rule).

    Used to select a source file or the classes a paper table lists (DEV-30); it learns nothing
    from the data. Row order and index labels are preserved. A name in ``keep`` that never occurs
    is an error, so a misspelt class cannot silently shrink the frame to nothing.
    """
    _require_columns(frame, [column], "restrict_rows")
    values = frame[column].astype(str)
    absent = sorted(set(keep) - set(values.unique()))
    if absent:
        raise ValueError(f"restrict_rows: {column!r} has no row equal to {absent}")
    out = frame.loc[values.isin(list(keep)).to_numpy()]
    report = FilterReport(f"restrict:{column}", len(frame), len(frame) - len(out))
    _log.info("restrict_rows(%s): dropped %d of %d rows", column, report.rows_dropped, len(frame))
    return CleanResult(out, (report,))


def drop_nonfinite(frame: pd.DataFrame, feature_columns: Sequence[str]) -> CleanResult:
    """Drop every row with NaN or +-inf in a numeric feature column.

    Non-numeric feature columns (NSL-KDD's string categoricals) are not inspected. A row is kept
    iff all its numeric features are finite; rows are never imputed (docs/ARCHITECTURE.md
    ``preprocess/``). Implements paper §3.2, Fig. 1 "Data Cleaning" stage.
    """
    _require_columns(frame, feature_columns, "drop_nonfinite")
    numeric = frame[list(feature_columns)].select_dtypes(include="number")
    keep = np.isfinite(numeric.to_numpy(dtype="float64")).all(axis=1)
    out = frame.loc[keep]
    report = FilterReport("nonfinite", len(frame), len(frame) - len(out))
    _log.info("drop_nonfinite: dropped %d of %d rows", report.rows_dropped, report.rows_before)
    return CleanResult(out, (report,))


def drop_duplicates(frame: pd.DataFrame, key_columns: Sequence[str]) -> CleanResult:
    """Drop rows whose ``key_columns`` equal those of an earlier row; the first occurrence stays.

    "Earlier" is frame row order. Build ``key_columns`` with :func:`dedupe_key`. Implements paper
    §3.2, Fig. 1 "Data Cleaning" stage.
    """
    _require_columns(frame, key_columns, "drop_duplicates")
    dup = frame.duplicated(subset=list(key_columns), keep="first").to_numpy()
    out = frame.loc[~dup]
    report = FilterReport("duplicates", len(frame), len(frame) - len(out))
    _log.info("drop_duplicates: dropped %d of %d rows", report.rows_dropped, report.rows_before)
    return CleanResult(out, (report,))


def clean_rows(
    frame: pd.DataFrame, feature_columns: Sequence[str], label_column: str
) -> CleanResult:
    """Non-finite filter, then duplicate filter (the order of the pre-registered D3 pipelines).

    Implements paper §3.2, Fig. 1 "Data Cleaning" stage. The duplicate key is :func:`dedupe_key`.
    """
    first = drop_nonfinite(frame, feature_columns)
    second = drop_duplicates(first.frame, dedupe_key(feature_columns, label_column))
    return CleanResult(second.frame, (*first.reports, *second.reports))
