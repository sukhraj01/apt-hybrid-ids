from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from apt_ids.util.config import ConfigError, DatasetConfig, RunConfig, load_run_config

VALID = """\
dataset:
  name: nsl_kdd
  raw_dir: data/raw/nsl_kdd
  sample_frac: 0.5
mode: honest
seed: 42
"""


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "run.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_valid_load_uses_documented_defaults(tmp_path: Path) -> None:
    cfg = load_run_config(_write(tmp_path, VALID))
    assert cfg.mode == "honest"
    assert cfg.seed == 42
    assert cfg.train_frac == 0.70
    assert cfg.n_folds == 5
    assert cfg.dataset.name == "nsl_kdd"
    assert cfg.dataset.sample_frac == 0.5
    assert cfg.dataset.raw_dir.is_absolute()


def test_explicit_overrides_and_null_sample_frac(tmp_path: Path) -> None:
    text = VALID.replace("sample_frac: 0.5", "sample_frac: null") + "train_frac: 0.8\nn_folds: 10\n"
    cfg = load_run_config(_write(tmp_path, text))
    assert cfg.dataset.sample_frac is None
    assert (cfg.train_frac, cfg.n_folds) == (0.8, 10)


def test_dataclass_defaults() -> None:
    cfg = RunConfig(dataset=DatasetConfig("x", Path("."), None), mode="paper", seed=0)
    assert cfg.train_frac == 0.70
    assert cfg.n_folds == 5


def test_frozen() -> None:
    cfg = RunConfig(dataset=DatasetConfig("x", Path("."), None), mode="paper", seed=0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        cfg.seed = 1  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        cfg.dataset.name = "y"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("old", "new", "key"),
    [
        ("seed: 42", "seed: 42\nbogus: 1", "bogus"),
        ("mode: honest", "mode: leaky", "mode"),
        ("seed: 42", "seed: true", "seed"),
        ("seed: 42", "seed: -1", "seed"),
        ("seed: 42", "seed: 1.5", "seed"),
        ("sample_frac: 0.5", "sample_frac: 0", "sample_frac"),
        ("sample_frac: 0.5", "sample_frac: 1.5", "sample_frac"),
        ("seed: 42", "seed: 42\ntrain_frac: 1.0", "train_frac"),
        ("seed: 42", "seed: 42\ntrain_frac: 0", "train_frac"),
        ("seed: 42", "seed: 42\nn_folds: 1", "n_folds"),
        ("seed: 42", "seed: 42\nn_folds: true", "n_folds"),
        ("  name: nsl_kdd", "  name: nsl_kdd\n  extra: 1", "extra"),
        ("  name: nsl_kdd\n", "", "name"),
    ],
)
def test_rejections_name_the_key(tmp_path: Path, old: str, new: str, key: str) -> None:
    with pytest.raises(ConfigError, match=key):
        load_run_config(_write(tmp_path, VALID.replace(old, new)))


def test_config_error_is_value_error() -> None:
    assert issubclass(ConfigError, ValueError)


def test_non_mapping_and_bad_yaml(tmp_path: Path) -> None:
    with pytest.raises(ConfigError):
        load_run_config(_write(tmp_path, "- a\n- b\n"))
    with pytest.raises(ConfigError):
        load_run_config(_write(tmp_path, "a: [unclosed"))


def test_dataset_source_defaults_to_none_and_parses(tmp_path: Path) -> None:
    assert load_run_config(_write(tmp_path, VALID)).dataset.source is None
    text = VALID.replace("  sample_frac: 0.5\n", "  sample_frac: 0.5\n  source: raw\n")
    assert load_run_config(_write(tmp_path, text)).dataset.source == "raw"
    bad = VALID.replace("  sample_frac: 0.5\n", "  sample_frac: 0.5\n  source: 3\n")
    with pytest.raises(ConfigError, match="source"):
        load_run_config(_write(tmp_path, bad))


def test_dataset_max_memory_gib_defaults_to_six_and_parses(tmp_path: Path) -> None:
    assert load_run_config(_write(tmp_path, VALID)).dataset.max_memory_gib == 6.0
    text = VALID.replace("  sample_frac: 0.5\n", "  sample_frac: 0.5\n  max_memory_gib: 2.5\n")
    assert load_run_config(_write(tmp_path, text)).dataset.max_memory_gib == 2.5
    for bad in ("0", "-1", "'big'", "true"):
        text = VALID.replace(
            "  sample_frac: 0.5\n", f"  sample_frac: 0.5\n  max_memory_gib: {bad}\n"
        )
        with pytest.raises(ConfigError, match="max_memory_gib"):
            load_run_config(_write(tmp_path, text))
