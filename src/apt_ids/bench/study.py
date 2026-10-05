"""One dataset's frozen study: config loader and the run selector (docs/DEVIATIONS.md DEV-29).

A *study* is the set of runs the M5 brief fixes for one dataset: ``paper_mode`` for each seed in
``paper_seeds`` and ``honest_mode`` for each arm in ``honest_arms`` at ``honest_seed``. Each run is
named (``paper-s0``, ``honest-U-s0``) so a long study can be split over processes or machines and
the logs merged later. This module only wires the config to ``bench/harness.py`` and
``bench/runlog.py``; it holds no pipeline logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, cast

import yaml

from apt_ids.bench.harness import (
    PipelineConfig,
    RunResult,
    StageCount,
    prepare_s2,
    run_honest_mode,
    run_paper_mode,
)
from apt_ids.bench.runlog import git_info, write_run_log
from apt_ids.data.contract import LoadedDataset
from apt_ids.data.sampling import Rounding
from apt_ids.models.registry import REGISTRY
from apt_ids.util.config import ConfigError, DatasetConfig, parse_dataset_config
from apt_ids.util.environment import environment_info
from apt_ids.util.logging import get_logger

_log = get_logger(__name__)

_STUDY_KEYS = frozenset(
    {
        "dataset",
        "within_column",
        "rounding",
        "corr_threshold",
        "mi_k",
        "test_size",
        "n_folds",
        "n_jobs",
        "paper_seeds",
        "honest_seed",
        "honest_arms",
        "models",
        "sampling",
        "keep_source_files",
        "keep_categories",
        "one_hot_columns",
    }
)
_OPTIONAL_KEYS = frozenset(
    {
        "within_column",
        "rounding",
        "n_jobs",
        "sampling",
        "keep_source_files",
        "keep_categories",
        "one_hot_columns",
    }
)


@dataclass(frozen=True)
class StudyConfig:
    """The dataset location plus the frozen pipeline and the run list."""

    dataset: DatasetConfig
    pipeline: PipelineConfig
    paper_seeds: tuple[int, ...]
    honest_seed: int
    honest_arms: tuple[Literal["U", "B"], ...]

    def run_ids(self) -> tuple[str, ...]:
        """Every run of the study, in execution order."""
        return (
            *(f"paper-s{s}" for s in self.paper_seeds),
            *(f"honest-{a}-s{self.honest_seed}" for a in self.honest_arms),
        )

    def seeds_of(self, runs: tuple[str, ...]) -> tuple[int, ...]:
        """The distinct seeds the named runs use (a streamed dataset samples only these)."""
        unknown = [r for r in runs if r not in self.run_ids()]
        if unknown:
            raise KeyError(f"unknown run(s) {unknown}; this study has {list(self.run_ids())}")
        return tuple(
            sorted(
                {
                    int(r.removeprefix("paper-s")) if r.startswith("paper-s") else self.honest_seed
                    for r in runs
                }
            )
        )


def _int_list(data: dict[str, Any], key: str) -> tuple[int, ...]:
    value = data.get(key)
    ok = isinstance(value, list) and value and all(isinstance(v, int) and v >= 0 for v in value)
    if not ok:
        raise ConfigError(f"{key}: must be a non-empty list of ints >= 0, got {value!r}")
    return tuple(cast(list[int], value))


def _name_list(data: dict[str, Any], key: str) -> tuple[str, ...] | None:
    """An optional non-empty list of distinct names; ``None`` when the key is absent."""
    if key not in data:
        return None
    value = data[key]
    ok = (
        isinstance(value, list)
        and value
        and all(isinstance(v, str) and v for v in value)
        and len(set(value)) == len(value)
    )
    if not ok:
        raise ConfigError(f"{key}: must be a non-empty list of distinct names, got {value!r}")
    return tuple(cast(list[str], value))


def load_study_config(path: Path) -> StudyConfig:
    """Load and validate a study YAML. Raises :class:`ConfigError` naming the offending key."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: invalid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: top level must be a mapping")
    unknown = sorted(set(data) - _STUDY_KEYS)
    if unknown:
        raise ConfigError(f"config: unknown key(s) {unknown}; allowed: {sorted(_STUDY_KEYS)}")
    missing = sorted(_STUDY_KEYS - _OPTIONAL_KEYS - set(data))
    if missing:
        raise ConfigError(f"config: missing required key(s) {missing}")

    dataset = parse_dataset_config(data["dataset"])
    sampling = data.get("sampling", True)
    if not isinstance(sampling, bool):
        raise ConfigError(f"sampling: must be true or false, got {sampling!r}")
    if sampling and dataset.sample_frac is None:
        raise ConfigError("dataset.sample_frac: required for a study with sampling")
    if not sampling and dataset.sample_frac is not None:
        raise ConfigError("dataset.sample_frac: must be null when sampling is false")
    models = data["models"]
    if not (isinstance(models, list) and models and all(isinstance(m, str) for m in models)):
        raise ConfigError(f"models: must be a non-empty list of names, got {models!r}")
    unknown_models = [m for m in models if m not in REGISTRY]
    if unknown_models:
        raise ConfigError(f"models: not registered: {unknown_models}")
    rounding = data.get("rounding", "half_up")
    if rounding not in ("half_up", "half_even"):
        raise ConfigError(f"rounding: must be half_up or half_even, got {rounding!r}")
    arms = data["honest_arms"]
    if not (
        isinstance(arms, list) and arms and set(arms) <= {"U", "B"} and len(set(arms)) == len(arms)
    ):
        raise ConfigError(f"honest_arms: must be a non-empty subset of ['U', 'B'], got {arms!r}")
    honest_seed = data["honest_seed"]
    if isinstance(honest_seed, bool) or not isinstance(honest_seed, int) or honest_seed < 0:
        raise ConfigError(f"honest_seed: must be an int >= 0, got {honest_seed!r}")
    within = data.get("within_column", "source_file")
    if within is not None and not isinstance(within, str):
        raise ConfigError(f"within_column: must be a string or null, got {within!r}")
    pipeline = PipelineConfig(
        dataset=dataset.name,
        sample_frac=dataset.sample_frac if sampling else None,
        model_names=tuple(models),
        within_column=within,
        rounding=cast(Rounding, rounding),
        corr_threshold=float(data["corr_threshold"]),
        mi_k=int(data["mi_k"]),
        test_size=float(data["test_size"]),
        n_folds=int(data["n_folds"]),
        n_jobs=int(data.get("n_jobs", 1)),
        keep_source_files=_name_list(data, "keep_source_files"),
        keep_categories=_name_list(data, "keep_categories"),
        one_hot_columns=_name_list(data, "one_hot_columns"),
    )
    return StudyConfig(
        dataset=dataset,
        pipeline=pipeline,
        paper_seeds=_int_list(data, "paper_seeds"),
        honest_seed=honest_seed,
        honest_arms=tuple(cast(list[Literal["U", "B"]], arms)),
    )


def run_one(study: StudyConfig, ds: LoadedDataset, run: str) -> RunResult:
    """Execute the named run of the study (see :meth:`StudyConfig.run_ids`)."""
    if run not in study.run_ids():
        raise KeyError(f"unknown run {run!r}; this study has {list(study.run_ids())}")
    if run.startswith("paper-s"):
        return run_paper_mode(ds, study.pipeline, int(run.removeprefix("paper-s")))
    arm = cast(Literal["U", "B"], run.split("-")[1])
    return run_honest_mode(ds, study.pipeline, study.honest_seed, arm)


def run_study(
    study: StudyConfig, ds: LoadedDataset, runs: tuple[str, ...], out_dir: Path, repo_root: Path
) -> list[Path]:
    """Run ``runs`` in order and write one log per run to ``out_dir``; returns the log paths."""
    env = environment_info()
    git = git_info(repo_root)  # read once: the logs written below must not make later logs dirty
    paths: list[Path] = []
    for run in runs:
        _log.info("study run %s starting", run)
        result = run_one(study, ds, run)
        paths.append(write_run_log(result, out_dir, env, git))
    return paths


def stage_counts(study: StudyConfig, ds: LoadedDataset, seed: int) -> tuple[StageCount, ...]:
    """S0-S2 counts for one seed with no model and no metric (the plumbing check)."""
    return prepare_s2(ds, study.pipeline, seed).stages
