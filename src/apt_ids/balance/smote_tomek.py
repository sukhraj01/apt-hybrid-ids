"""Thin typed wrapper around imbalanced-learn's ``SMOTETomek`` (``fit_resample`` only).

Implements paper Fig. 1 "Data Sampling"/balancing stage (§3.2: SMOTETomek). There is deliberately
NO ``mode`` parameter (docs/ARCHITECTURE.md D3): whether it is called on the full data
(``paper_mode``) or on a training fold only (``honest_mode``) is ``bench/harness.py``'s business.
Every ``SMOTETomek`` argument is imbalanced-learn's default except ``random_state`` (DEV-01 FILL).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
import pandas as pd
from imblearn.combine import SMOTETomek

from apt_ids.util.logging import get_logger

_log = get_logger(__name__)


@dataclass(frozen=True)
class BalanceReport:
    """Counts around one ``fit_resample`` call (binary label, classes in sorted order).

    ``synthetic`` is the number of rows SMOTE created (class count after oversampling minus the
    count before, summed over classes). ``tomek_links_removed`` is derived, not read from
    imbalanced-learn: the default ``TomekLinks(sampling_strategy="all")`` removes both members of a
    link, one per class, so a class that SMOTE brought to ``n_after_smote`` and that ends at ``n``
    lost ``n_after_smote - n`` rows, and that number is the link count. ``None`` if the two classes
    lost different numbers (cannot be read as links).
    """

    n_before: dict[int, int]
    n_after_smote: dict[int, int]
    n_after: dict[int, int]
    synthetic: int
    tomek_links_removed: int | None

    @property
    def n_total_after(self) -> int:
        return sum(self.n_after.values())


def _counts(y: pd.Series) -> dict[int, int]:
    vc = y.value_counts().sort_index()
    return {int(str(k)): int(v) for k, v in vc.items()}


def _resample(
    x: pd.DataFrame, y: pd.Series, seed: int
) -> tuple[SMOTETomek, pd.DataFrame, pd.Series, BalanceReport]:
    """One ``SMOTETomek(random_state=seed).fit_resample`` call, its output and its report."""
    if len(x) != len(y):
        raise ValueError(f"x has {len(x)} rows but y has {len(y)}")
    before = _counts(y)
    if len(before) != 2:
        raise ValueError(f"smote_tomek needs exactly two classes, got {sorted(before)}")
    sampler = SMOTETomek(random_state=seed)
    x_res, y_res = sampler.fit_resample(x, y)
    x_out = pd.DataFrame(x_res, columns=x.columns).reset_index(drop=True)
    y_out = pd.Series(y_res, name=y.name).reset_index(drop=True)
    after = _counts(y_out)

    # SMOTE (strategy "auto") raises every class to the majority count.
    target = max(before.values())
    after_smote = dict.fromkeys(before, target)
    synthetic = sum(after_smote[c] - before[c] for c in before)
    lost = {c: after_smote[c] - after.get(c, 0) for c in before}
    links = lost[min(lost)] if len(set(lost.values())) == 1 else None
    report = BalanceReport(before, after_smote, after, synthetic, links)
    _log.info(
        "smote_tomek: n %s -> %s (synthetic %d, tomek links %s)",
        before,
        after,
        synthetic,
        links,
    )
    return sampler, x_out, y_out, report


def smote_tomek(
    x: pd.DataFrame, y: pd.Series, seed: int
) -> tuple[pd.DataFrame, pd.Series, BalanceReport]:
    """``SMOTETomek(random_state=seed).fit_resample(x, y)`` with a report.

    ``x`` must be numeric and finite; ``y`` binary. Returns the resampled frame (same columns,
    fresh RangeIndex) and series (same name) plus a :class:`BalanceReport`. Implements Fig. 1
    balancing stage; everything but ``random_state`` is imbalanced-learn's default.
    """
    _, x_out, y_out, report = _resample(x, y, seed)
    return x_out, y_out, report


@dataclass(frozen=True)
class MarkedResample:
    """A SMOTETomek output with every row marked real or synthetic (docs/DEVIATIONS.md DEV-33).

    ``x`` / ``y`` equal what :func:`smote_tomek` returns for the same input and seed (same rows,
    same order). ``is_synthetic[i]`` is ``True`` for a row SMOTE created and Tomek kept;
    ``source_index[i]`` is the positional index of the input row a real output row is, and ``-1``
    for a synthetic one. ``real_removed`` / ``synthetic_removed`` count the rows Tomek links took
    out (real input rows absent from the output; created rows that did not survive).
    """

    x: pd.DataFrame
    y: pd.Series
    is_synthetic: npt.NDArray[np.bool_]
    source_index: npt.NDArray[np.int64]
    report: BalanceReport
    real_removed: int
    synthetic_removed: int

    @property
    def n_real(self) -> int:
        return int((~self.is_synthetic).sum())

    @property
    def n_synthetic(self) -> int:
        return int(self.is_synthetic.sum())


def smote_tomek_marked(x: pd.DataFrame, y: pd.Series, seed: int) -> MarkedResample:
    """:func:`smote_tomek` plus the real / synthetic mark of every output row.

    The mark is derived from the one ``SMOTETomek`` call: SMOTE appends its synthetic rows after
    the ``n`` input rows and the Tomek step selects rows by index (``tomek_.sample_indices_``, the
    kept positions in SMOTE's output), so a kept position ``>= n`` is synthetic and a kept
    position ``< n`` is input row ``position``. Raises ``RuntimeError`` if the kept positions do
    not line up with the output (not ascending, wrong count, or a real output row that is not
    exactly its input row), so a library change cannot silently mislabel rows.
    """
    sampler, x_out, y_out, report = _resample(x, y, seed)
    n = len(x)
    kept = np.asarray(sampler.tomek_.sample_indices_, dtype=np.int64)
    if kept.shape != (len(x_out),) or (kept.size > 1 and not np.all(np.diff(kept) > 0)):
        raise RuntimeError("SMOTETomek kept positions do not line up with its output")
    is_synthetic = kept >= n
    source_index = np.where(is_synthetic, -1, kept).astype(np.int64)
    real = ~is_synthetic
    if not np.array_equal(x_out.to_numpy()[real], x.to_numpy()[source_index[real]]):
        raise RuntimeError("a real SMOTETomek output row differs from its input row")
    if not np.array_equal(y_out.to_numpy()[real], y.to_numpy()[source_index[real]]):
        raise RuntimeError("a real SMOTETomek output label differs from its input label")
    n_syn = int(is_synthetic.sum())
    return MarkedResample(
        x_out,
        y_out,
        is_synthetic,
        source_index,
        report,
        real_removed=n - int(real.sum()),
        synthetic_removed=report.synthetic - n_syn,
    )
