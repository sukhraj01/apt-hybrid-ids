"""The streaming S1 path for a dataset too large to hold (CSE-CIC-IDS2018, DEV-32).

``cic_ids2018.load`` refuses above ``DatasetConfig.max_memory_gib`` (the full S0 is about 21 GiB).
This module streams the ten files twice through the DEV-22 per-file sampler for exactly the seeds
a study needs, and hands the harness a :class:`PresampledDataset`: a ``LoadedDataset`` whose
``frame`` is an EMPTY frame with the S0 columns (S0 is never in memory), plus the S0 counts read
from the stream and one S1 frame per seed. ``bench/harness.py::prepare_s2`` uses them; every step
after S1 is the unchanged code. No pipeline logic lives here.
"""

from __future__ import annotations

import resource
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass, field

import pandas as pd

from apt_ids.data import cic_ids2018
from apt_ids.data.contract import LoadedDataset, LoaderError
from apt_ids.data.sampling import Rounding, sample_streaming_seeds
from apt_ids.util.config import ConfigError, DatasetConfig
from apt_ids.util.logging import get_logger

_log = get_logger(__name__)


@dataclass(frozen=True)
class PresampledDataset(LoadedDataset):
    """A dataset whose S1 was drawn by a streaming sampler; ``frame`` is empty (S0 not in memory).

    ``s0_rows`` / ``s0_label_counts`` / ``s0_category_counts`` are the stream's pass-1 counts;
    ``s1_frames`` maps each seed to its sampled rows (all S0 columns, ``source_file`` included);
    ``frac`` / ``within_column`` / ``rounding`` record how S1 was drawn so the harness can refuse
    a study whose sampling differs.
    """

    s0_rows: int = 0
    s0_label_counts: dict[str, int] = field(default_factory=dict)
    s0_category_counts: dict[str, int] = field(default_factory=dict)
    s1_frames: dict[int, pd.DataFrame] = field(default_factory=dict)
    frac: float = 0.0
    within_column: str | None = None
    rounding: Rounding = "half_up"
    sample_seconds: float = 0.0

    def s1_for(self, seed: int) -> pd.DataFrame:
        """The S1 frame drawn for ``seed``; a seed it was not built for raises."""
        if seed not in self.s1_frames:
            raise ConfigError(
                f"presampled dataset has S1 for seeds {sorted(self.s1_frames)}, not {seed}"
            )
        return self.s1_frames[seed]

    def require_sampling(self, frac: float, within_column: str | None, rounding: str) -> None:
        """Raise unless the study's sampling is the one this S1 was drawn with."""
        if (frac, within_column, rounding) != (self.frac, self.within_column, self.rounding):
            raise ConfigError(
                f"study samples (frac={frac}, within={within_column!r}, rounding={rounding!r}) "
                f"but S1 was streamed with (frac={self.frac}, within={self.within_column!r}, "
                f"rounding={self.rounding!r})"
            )


def _peak_rss_gib() -> float:
    """Peak resident set size of this process in GiB (``ru_maxrss`` is KiB on Linux, B on macOS)."""
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / (2**30 if sys.platform == "darwin" else 2**20)


def check_chunk_memory(config: DatasetConfig, chunk_rows: int) -> int:
    """Estimated bytes of one chunk; raise :class:`LoaderError` above ``config.max_memory_gib``.

    The same per-row estimate ``cic_ids2018.estimate_load_bytes`` uses (``BYTES_PER_ROW`` x 2: the
    parsed chunk and its raw lines coexist). The streaming path holds one chunk plus the samples.
    """
    peak = chunk_rows * cic_ids2018.BYTES_PER_ROW * 2
    if peak > config.max_memory_gib * 2**30:
        raise LoaderError(
            f"one streaming chunk of {chunk_rows:,} rows needs about {peak / 2**30:.2f} GiB, above "
            f"max_memory_gib={config.max_memory_gib}; lower chunk_rows"
        )
    return peak


def load_cse_cic_ids2018(
    config: DatasetConfig,
    *,
    frac: float,
    within_column: str | None,
    rounding: Rounding,
    seeds: Sequence[int],
    chunk_rows: int = cic_ids2018.DEFAULT_CHUNK_ROWS,
) -> PresampledDataset:
    """Stream the ten files twice and return S0 counts plus S1 for every seed in ``seeds``.

    Implements paper §3.2's per-file stratified sampling (``frac`` of each class of each file)
    without holding S0 (DEV-22 two-pass sampler, one read for all seeds). Only the per-file scope
    exists (``within_column`` must be ``source_file``): the study's spec is per-file (DEV-32).
    """
    if within_column != cic_ids2018.SOURCE_FILE_COLUMN:
        raise ConfigError(
            f"cse_cic_ids2018 streams per file: within_column must be "
            f"{cic_ids2018.SOURCE_FILE_COLUMN!r}, got {within_column!r}"
        )
    if not seeds:
        raise ConfigError("at least one seed is required")
    chunk_bytes = check_chunk_memory(config, chunk_rows)
    _log.info(
        "streaming S1 for seeds %s: frac %s, chunk %d rows (~%.2f GiB), max_memory_gib %s",
        list(seeds),
        frac,
        chunk_rows,
        chunk_bytes / 2**30,
        config.max_memory_gib,
    )
    t0 = time.perf_counter()
    stats = cic_ids2018.StreamStats()
    samples = sample_streaming_seeds(
        cic_ids2018.chunk_source(config, chunk_rows, stats),
        cic_ids2018.CATEGORY_COLUMN,
        frac,
        list(seeds),
        per_file=True,
        rounding=rounding,
        source_column=cic_ids2018.SOURCE_FILE_COLUMN,
    )
    seconds = time.perf_counter() - t0

    first = samples[seeds[0]]
    category_counts: dict[str, int] = {}
    for cell, n in first.cell_sizes.items():
        if not (isinstance(cell, tuple) and len(cell) == 2):
            raise LoaderError(f"per-file sampler returned a non-(file, class) cell {cell!r}")
        category_counts[cell[1]] = category_counts.get(cell[1], 0) + n
    category_counts = dict(sorted(category_counts.items()))
    benign = category_counts.get(cic_ids2018.BENIGN_CATEGORY, 0)
    total = sum(category_counts.values())
    label_counts = {"0": benign, "1": total - benign}
    if total != sum(stats.rows.values()):
        raise LoaderError(f"stream counted {total} rows in pass 1 but yielded {stats.rows}")
    _log.info(
        "S0 streamed: %d rows (%s header lines dropped); S1 sizes %s; %.0f s; peak RSS %.2f GiB",
        total,
        sum(stats.header_artifacts.values()),
        {sd: len(smp.frame) for sd, smp in samples.items()},
        seconds,
        _peak_rss_gib(),
    )
    frames = {sd: smp.frame for sd, smp in samples.items()}
    template = frames[seeds[0]].iloc[:0]
    return PresampledDataset(
        frame=template,
        label_column=cic_ids2018.LABEL_COLUMN,
        category_column=cic_ids2018.CATEGORY_COLUMN,
        natural_positive_rate=(total - benign) / total if total else float("nan"),
        raw_label_column=cic_ids2018.ATTACK_TYPE_COLUMN,
        metadata_columns=(cic_ids2018.TIMESTAMP_COLUMN, cic_ids2018.SOURCE_FILE_COLUMN),
        s0_rows=total,
        s0_label_counts=label_counts,
        s0_category_counts=category_counts,
        s1_frames=frames,
        frac=frac,
        within_column=within_column,
        rounding=rounding,
        sample_seconds=seconds,
    )
