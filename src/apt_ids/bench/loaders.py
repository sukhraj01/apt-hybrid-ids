"""Dataset name -> loader, so a study's dataset is a config object (docs/DEVIATIONS.md DEV-30/32).

Most datasets load S0 whole (``LOADERS``). A dataset too large to hold (CSE-CIC-IDS2018) is
streamed straight to S1 for the seeds a run needs (``STREAMING``, ``bench/streaming.py``).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from pathlib import Path

from apt_ids.bench.streaming import load_cse_cic_ids2018
from apt_ids.bench.study import StudyConfig
from apt_ids.data import cic_ids2017, nsl_kdd, unsw_nb15
from apt_ids.data.contract import LoadedDataset
from apt_ids.util.config import ConfigError, DatasetConfig

LOADERS: dict[str, Callable[[DatasetConfig, int], LoadedDataset]] = {
    "cic_ids2017": cic_ids2017.load,
    "nsl_kdd": nsl_kdd.load,
    "unsw_nb15": unsw_nb15.load,
}
# Datasets handed to the harness already sampled: name -> dataset-specific streaming loader.
STREAMING: frozenset[str] = frozenset({"cse_cic_ids2018"})


def load_study_dataset(
    study: StudyConfig, raw_dir: Path | None = None, seeds: Sequence[int] | None = None
) -> LoadedDataset:
    """Stage S0 of the study's dataset (S1 per seed for a streamed one).

    ``raw_dir`` overrides ``dataset.raw_dir`` when given. Whole-S0 loaders never sample (the
    harness does, or not, per the study): the seed is unused. A streamed dataset needs ``seeds``
    (the seeds of the runs that will use it; default: the study's ``paper_seeds`` and
    ``honest_seed``).
    """
    name = study.dataset.name
    config = study.dataset if raw_dir is None else replace(study.dataset, raw_dir=raw_dir.resolve())
    if name in STREAMING:
        p = study.pipeline
        if p.sample_frac is None:
            raise ConfigError(f"dataset {name!r} is streamed and needs a sampling fraction")
        wanted = tuple(sorted(set(seeds) if seeds else {*study.paper_seeds, study.honest_seed}))
        return load_cse_cic_ids2018(
            config,
            frac=p.sample_frac,
            within_column=p.within_column,
            rounding=p.rounding,
            seeds=wanted,
        )
    if name not in LOADERS:
        known = sorted({*LOADERS, *STREAMING})
        raise ConfigError(f"dataset.name: no loader for {name!r}; known: {known}")
    return LOADERS[name](config, 0)
