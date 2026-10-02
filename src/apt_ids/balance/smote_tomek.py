"""Thin typed wrapper around imbalanced-learn's ``SMOTETomek`` (``fit_resample`` only).

Implements paper Fig. 1 "Data Sampling"/balancing stage (§3.2: SMOTETomek). There is deliberately
NO ``mode`` parameter (docs/ARCHITECTURE.md D3): whether it is called on the full data
(``paper_mode``) or on a training fold only (``honest_mode``) is ``bench/harness.py``'s business.
Every ``SMOTETomek`` argument is imbalanced-learn's default except ``random_state`` (DEV-01 FILL).
"""

from __future__ import annotations

from dataclasses import dataclass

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


def smote_tomek(
    x: pd.DataFrame, y: pd.Series, seed: int
) -> tuple[pd.DataFrame, pd.Series, BalanceReport]:
    """``SMOTETomek(random_state=seed).fit_resample(x, y)`` with a report.

    ``x`` must be numeric and finite; ``y`` binary. Returns the resampled frame (same columns,
    fresh RangeIndex) and series (same name) plus a :class:`BalanceReport`. Implements Fig. 1
    balancing stage; everything but ``random_state`` is imbalanced-learn's default.
    """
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
    return x_out, y_out, report
