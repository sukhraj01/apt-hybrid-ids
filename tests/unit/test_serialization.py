from __future__ import annotations

import dataclasses
import math
from pathlib import Path

import pytest

from apt_ids.util.config import DatasetConfig, RunConfig
from apt_ids.util.serialization import canonical_json, config_hash

# GOLDEN: if canonicalisation ever changes, this fails and RESULTS.md run hashes stop being
# comparable. Do not update the literal without a deliberate, documented migration.
# Migration 1 (session 13, DEV-19): DatasetConfig gained ``source``; every config hash changed.
# No RESULTS.md row or log carried a config hash at that point, so nothing became incomparable.
# Previous literal: 59946ddf54a1a4e2684fa9fabbffcaf5491644ac6c8abd29bf1c7fa2284d7d7a
# Migration 2 (session 17, DEV-22): DatasetConfig gained ``max_memory_gib`` (default 6.0); every
# config hash changed again. Still no RESULTS.md row or log carries a config hash.
# Previous literal: 20d2308bbf97f4b3a054a53c2ef6ed9f000430bee83390be087d4133dfeaf22e
GOLDEN_HASH = "370d9b41c7954b697c8df9185775ac29d7af0d78534ffbc15d3828d94ddb7e29"


def _cfg() -> RunConfig:
    return RunConfig(
        dataset=DatasetConfig("nsl_kdd", Path("data/raw/nsl_kdd"), 0.5), mode="honest", seed=42
    )


def test_golden_hash() -> None:
    assert config_hash(_cfg()) == GOLDEN_HASH
    assert len(GOLDEN_HASH) == 64


def test_canonical_form_shape() -> None:
    assert canonical_json({"b": 1, "a": [1, 2]}) == '{"a":[1,2],"b":1}'


def test_key_order_independent() -> None:
    assert config_hash({"a": 1, "b": 2}) == config_hash({"b": 2, "a": 1})


def test_dataclass_equals_dict_form() -> None:
    cfg = _cfg()
    as_dict = {
        "dataset": {
            "name": "nsl_kdd",
            "raw_dir": "data/raw/nsl_kdd",
            "sample_frac": 0.5,
            "source": None,
            "max_memory_gib": 6.0,
        },
        "mode": "honest",
        "seed": 42,
        "train_frac": 0.70,
        "n_folds": 5,
    }
    assert config_hash(cfg) == config_hash(as_dict)


def test_any_single_field_change_changes_hash() -> None:
    base = _cfg()
    variants = [
        dataclasses.replace(base, mode="paper"),
        dataclasses.replace(base, seed=43),
        dataclasses.replace(base, train_frac=0.71),
        dataclasses.replace(base, n_folds=6),
        dataclasses.replace(base, dataset=dataclasses.replace(base.dataset, name="x")),
        dataclasses.replace(base, dataset=dataclasses.replace(base.dataset, raw_dir=Path("y"))),
        dataclasses.replace(base, dataset=dataclasses.replace(base.dataset, sample_frac=None)),
        dataclasses.replace(base, dataset=dataclasses.replace(base.dataset, source="raw")),
        dataclasses.replace(base, dataset=dataclasses.replace(base.dataset, max_memory_gib=1.0)),
    ]
    hashes = {config_hash(v) for v in variants} | {config_hash(base)}
    assert len(hashes) == len(variants) + 1


def test_tuple_equals_list() -> None:
    assert config_hash({"k": (1, 2)}) == config_hash({"k": [1, 2]})


def test_path_normalised_to_posix() -> None:
    assert canonical_json(Path("a") / "b") == '"a/b"'
    assert config_hash(Path("a/b")) == config_hash("a/b")


def test_bool_not_confused_with_int() -> None:
    assert canonical_json(True) == "true"
    assert config_hash(True) != config_hash(1)


def test_ascii_only() -> None:
    assert canonical_json("é") == '"\\u00e9"'


@pytest.mark.parametrize(
    "bad", [math.nan, math.inf, -math.inf, {1, 2}, frozenset({1}), b"x", object(), {1: "a"}]
)
def test_unsupported_rejected(bad: object) -> None:
    with pytest.raises(TypeError):
        canonical_json(bad)


def test_nested_unsupported_rejected() -> None:
    with pytest.raises(TypeError):
        config_hash({"a": [1, {"b": {1}}]})
