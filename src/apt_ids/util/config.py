"""Run configuration: frozen dataclasses and a strict YAML loader.

Every field has a documented source in ``docs/``. Fields are added only when a module needs
them (M3 adds the rest); an unknown YAML key is an error, never silently ignored.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, get_args

import yaml

Mode = Literal["paper", "honest"]
_MODES: tuple[str, ...] = get_args(Mode)

_DATASET_KEYS = frozenset({"name", "raw_dir", "sample_frac", "source", "max_memory_gib"})
_RUN_KEYS = frozenset({"dataset", "mode", "seed", "train_frac", "n_folds"})


class ConfigError(ValueError):
    """A run config is malformed; the message names the offending key."""


@dataclass(frozen=True)
class DatasetConfig:
    """Where a dataset lives and how much of it to ingest (``None`` = all rows).

    ``source`` names which file set a loader reads when a dataset has several (UNSW-NB15:
    ``"partition"`` or ``"raw"``, DEV-19). It has no default meaning: a loader that needs it
    raises ``LoaderError`` when it is ``None`` or unknown.

    ``max_memory_gib`` is the in-memory size above which a loader's ``load()`` refuses to build the
    whole dataset and raises ``LoaderError`` pointing at the streaming sampler (CSE-CIC-IDS2018,
    DEV-22). Default 6.0 (the dev box has 8 GiB, ``CLAUDE.md`` §6).
    """

    name: str
    raw_dir: Path
    sample_frac: float | None
    source: str | None = None
    max_memory_gib: float = 6.0


@dataclass(frozen=True)
class RunConfig:
    """One pipeline run. Defaults are the documented values: 70:30 split (DEV-02), k=5 (DEV-13)."""

    dataset: DatasetConfig
    mode: Mode
    seed: int
    train_frac: float = 0.70
    n_folds: int = 5


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_real(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _check_keys(section: str, data: dict[str, Any], allowed: frozenset[str]) -> None:
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise ConfigError(f"{section}: unknown key(s) {unknown}; allowed: {sorted(allowed)}")


def _require(section: str, data: dict[str, Any], key: str) -> Any:
    if key not in data:
        raise ConfigError(f"{section}: missing required key '{key}'")
    return data[key]


def parse_dataset_config(data: object) -> DatasetConfig:
    if not isinstance(data, dict):
        raise ConfigError("dataset: must be a mapping")
    _check_keys("dataset", data, _DATASET_KEYS)
    name = _require("dataset", data, "name")
    if not isinstance(name, str) or not name:
        raise ConfigError("dataset.name: must be a non-empty string")
    raw_dir = _require("dataset", data, "raw_dir")
    if not isinstance(raw_dir, str) or not raw_dir:
        raise ConfigError("dataset.raw_dir: must be a non-empty string path")
    frac = data.get("sample_frac")
    if frac is not None and not (_is_real(frac) and 0 < frac <= 1):
        raise ConfigError(f"dataset.sample_frac: must be null or in (0, 1], got {frac!r}")
    source = data.get("source")
    if source is not None and (not isinstance(source, str) or not source):
        raise ConfigError(f"dataset.source: must be null or a non-empty string, got {source!r}")
    max_memory = data.get("max_memory_gib", DatasetConfig.max_memory_gib)
    if not (_is_real(max_memory) and max_memory > 0):
        raise ConfigError(f"dataset.max_memory_gib: must be a number > 0, got {max_memory!r}")
    return DatasetConfig(
        name=name,
        raw_dir=Path(raw_dir).expanduser().resolve(),
        sample_frac=None if frac is None else float(frac),
        source=source,
        max_memory_gib=float(max_memory),
    )


def load_run_config(path: Path) -> RunConfig:
    """Load and validate a :class:`RunConfig` from YAML. Raises :class:`ConfigError`."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: invalid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: top level must be a mapping")
    _check_keys("config", data, _RUN_KEYS)

    dataset = parse_dataset_config(_require("config", data, "dataset"))
    mode = _require("config", data, "mode")
    if mode not in _MODES:
        raise ConfigError(f"mode: must be one of {list(_MODES)}, got {mode!r}")
    seed = _require("config", data, "seed")
    if not _is_int(seed) or seed < 0:
        raise ConfigError(f"seed: must be an int >= 0, got {seed!r}")

    defaults = RunConfig(dataset=dataset, mode=mode, seed=seed)
    train_frac = data.get("train_frac", defaults.train_frac)
    if not (_is_real(train_frac) and 0 < train_frac < 1):
        raise ConfigError(f"train_frac: must be in (0, 1), got {train_frac!r}")
    n_folds = data.get("n_folds", defaults.n_folds)
    if not _is_int(n_folds) or n_folds < 2:
        raise ConfigError(f"n_folds: must be an int >= 2, got {n_folds!r}")

    return RunConfig(
        dataset=dataset, mode=mode, seed=seed, train_frac=float(train_frac), n_folds=n_folds
    )
