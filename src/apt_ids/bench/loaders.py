"""Dataset name -> loader, so a study's dataset is a config object (docs/DEVIATIONS.md DEV-30)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from apt_ids.bench.study import StudyConfig
from apt_ids.data import cic_ids2017, nsl_kdd, unsw_nb15
from apt_ids.data.contract import LoadedDataset
from apt_ids.util.config import ConfigError, DatasetConfig

LOADERS: dict[str, Callable[[DatasetConfig, int], LoadedDataset]] = {
    "cic_ids2017": cic_ids2017.load,
    "nsl_kdd": nsl_kdd.load,
    "unsw_nb15": unsw_nb15.load,
}


def load_study_dataset(study: StudyConfig, raw_dir: Path | None = None) -> LoadedDataset:
    """Stage S0 of the study's dataset; ``raw_dir`` overrides ``dataset.raw_dir`` when given.

    Loaders never sample (the harness does, or not, per the study): the seed is unused here.
    """
    name = study.dataset.name
    if name not in LOADERS:
        raise ConfigError(f"dataset.name: no loader for {name!r}; known: {sorted(LOADERS)}")
    config = study.dataset if raw_dir is None else replace(study.dataset, raw_dir=raw_dir.resolve())
    return LOADERS[name](config, 0)
