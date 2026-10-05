"""M5d: the CSE-CIC-IDS2018 study spec, the streaming S1 path, the Protocol one-hot key, the disk
guard (docs/DEVIATIONS.md DEV-32). Synthetic day files only: no real data."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from bench_fixtures import FAST, make_dataset

from apt_ids.bench import guard, harness
from apt_ids.bench.cli import main as cli_main
from apt_ids.bench.harness import PipelineConfig, prepare_s2, run_config_dict
from apt_ids.bench.loaders import LOADERS, STREAMING, load_study_dataset
from apt_ids.bench.runlog import run_log_payload
from apt_ids.bench.streaming import PresampledDataset, check_chunk_memory, load_cse_cic_ids2018
from apt_ids.bench.study import StudyConfig, load_study_config
from apt_ids.data import cic_ids2018 as m
from apt_ids.data.contract import LoadedDataset, LoaderError
from apt_ids.data.sampling import stratified_sample
from apt_ids.models.registry import PAPER_MODEL_NAMES, ModelConfig
from apt_ids.preprocess.features import OneHotEncoder
from apt_ids.util.config import ConfigError, DatasetConfig
from apt_ids.util.serialization import config_hash

REPO = Path(__file__).resolve().parents[2]
CONFIG = REPO / "configs" / "cse_cic_ids2018_m5.yaml"
LOGS = REPO / "results" / "logs"
NAMES = ["Dst Port", "Protocol", "Timestamp", *[f"Feat {i}" for i in range(76)], "Label"]


# ------------------------------------------------------------------ the frozen CSE spec
def test_the_frozen_cse_study_config_loads() -> None:
    study = load_study_config(CONFIG)
    p = study.pipeline
    assert study.dataset.name == "cse_cic_ids2018" and "cse_cic_ids2018" in STREAMING
    assert "cse_cic_ids2018" not in LOADERS  # never loaded whole
    assert study.dataset.sample_frac == 0.002 and p.sample_frac == 0.002
    assert study.dataset.max_memory_gib == 6.0
    assert p.within_column == "source_file" and p.rounding == "half_up"
    assert p.one_hot_columns == ("Protocol",)
    assert p.keep_source_files is None and p.keep_categories is None
    assert p.corr_threshold == 0.90 and p.mi_k == 30
    assert p.test_size == 0.3 and p.n_folds == 5 and p.n_jobs == 1
    assert study.paper_seeds == (0, 1, 2) and study.honest_seed == 0
    assert study.honest_arms == ("U", "B")
    assert set(p.model_names) == {*PAPER_MODEL_NAMES, "hybrid_proba_avg"}
    assert len(p.model_names) == 15
    assert study.run_ids() == ("paper-s0", "paper-s1", "paper-s2", "honest-U-s0", "honest-B-s0")


def test_seeds_of_returns_only_the_seeds_the_runs_use() -> None:
    study = load_study_config(CONFIG)
    assert study.seeds_of(("paper-s2",)) == (2,)
    assert study.seeds_of(("honest-U-s0", "honest-B-s0", "paper-s0")) == (0,)
    assert study.seeds_of(study.run_ids()) == (0, 1, 2)
    with pytest.raises(KeyError, match="unknown run"):
        study.seeds_of(("paper-s9",))


# ------------------------------- earlier studies still resolve to their frozen config hashes
def _rebuild(config_file: str, log: dict[str, object]) -> dict[str, object]:
    study = load_study_config(REPO / "configs" / config_file)
    config = log["config"]
    assert isinstance(config, dict)
    model_cfg = ModelConfig(
        n_jobs=study.pipeline.n_jobs,
        forbidden_columns=tuple(config["model_config"]["forbidden_columns"]),
    )
    mode, arm, seed = log["mode"], log["arm"], log["seed"]
    assert isinstance(mode, str) and isinstance(arm, str) and isinstance(seed, int)
    return run_config_dict(study.pipeline, mode, arm, seed, model_cfg)


_FROZEN = [
    (cfg, path)
    for cfg, glob in (
        ("nsl_kdd_m5.yaml", "run_nsl_kdd_*.json"),
        ("unsw_nb15_m5.yaml", "run_unsw_nb15_*.json"),
        ("cic_ids2017_m5.yaml", "run_cic_ids2017_*.json"),
    )
    for path in sorted(LOGS.glob(glob))
]


def test_all_fifteen_committed_logs_of_the_three_earlier_studies_are_present() -> None:
    assert len(_FROZEN) == 15


@pytest.mark.parametrize("cfg_log", _FROZEN, ids=lambda t: t[1].stem[:44])
def test_earlier_config_hashes_are_unchanged_by_the_cse_keys(cfg_log: tuple[str, Path]) -> None:
    cfg, path = cfg_log
    log = json.loads(path.read_text("utf-8"))
    rebuilt = _rebuild(cfg, log)
    assert "one_hot_columns" not in rebuilt["pipeline"]  # type: ignore[operator]
    assert json.loads(json.dumps(rebuilt)) == log["config"]
    assert config_hash(rebuilt) == log["config_hash"]


def test_one_hot_columns_is_hashed_only_when_set() -> None:
    base = PipelineConfig("d", 0.5, FAST)
    mc = ModelConfig(n_jobs=1, forbidden_columns=())
    off = run_config_dict(base, "paper", "paper", 0, mc)
    on = run_config_dict(
        dataclasses.replace(base, one_hot_columns=("Protocol",)), "paper", "paper", 0, mc
    )
    assert "one_hot_columns" not in off["pipeline"]
    assert on["pipeline"]["one_hot_columns"] == ["Protocol"] or on["pipeline"][
        "one_hot_columns"
    ] == ("Protocol",)
    assert config_hash(off) != config_hash(on)


def test_the_study_key_must_be_a_non_empty_list_of_distinct_names(tmp_path: Path) -> None:
    text = CONFIG.read_text("utf-8")
    for bad in (
        "one_hot_columns: []",
        "one_hot_columns: [Protocol, Protocol]",
        "one_hot_columns: 3",
    ):
        path = tmp_path / "bad.yaml"
        path.write_text(
            text.replace("one_hot_columns:            # paper", f"{bad}  # paper").replace(
                "  - Protocol                # strict", "# strict"
            ),
            "utf-8",
        )
        with pytest.raises(ConfigError, match="one_hot_columns"):
            load_study_config(path)


# ----------------------------------------------------- the strict one-hot of a NUMERIC Protocol
def _cse_like(n: int = 1_200, seed: int = 0) -> LoadedDataset:
    rng = np.random.default_rng(seed)
    label = (rng.random(n) < 0.2).astype("int64")
    frame = pd.DataFrame(
        {
            "Dst Port": np.where(label == 1, 80.0, rng.integers(1, 65535, n)),
            "Protocol": rng.choice([0.0, 6.0, 17.0], size=n),
            "Flow Duration": rng.normal(size=n) + label,
            "Flow Byts/s": rng.normal(size=n),
            "Flow Pkts/s": rng.normal(size=n),
        }
    )
    frame.loc[3, "Flow Byts/s"] = np.nan
    frame.loc[5, "Flow Byts/s"] = np.inf
    frame.loc[7, "Flow Pkts/s"] = -np.inf
    frame["Timestamp"] = "02/03/2018 08:47:38"
    frame["attack_type"] = np.where(label == 1, "Bot", "Benign")
    frame["attack_category"] = np.where(label == 1, "Bot", "Benign")
    frame["label"] = label
    frame["source_file"] = np.where(np.arange(n) % 2 == 0, "Friday-02-03-2018", "Friday-16-02-2018")
    return LoadedDataset(
        frame=frame,
        label_column="label",
        category_column="attack_category",
        natural_positive_rate=float(label.mean()),
        raw_label_column="attack_type",
        metadata_columns=("Timestamp", "source_file"),
    )


def _cfg(**kw: object) -> PipelineConfig:
    base = dataclasses.replace(
        load_study_config(CONFIG).pipeline, sample_frac=0.5, mi_k=5, model_names=FAST
    )
    return dataclasses.replace(base, **kw)


def test_protocol_is_one_hot_in_the_model_matrix_before_selection_and_dst_port_is_in() -> None:
    ds = _cse_like()
    prep = prepare_s2(ds, _cfg(), seed=0)
    cols = list(prep.x.columns)
    assert "Protocol" not in cols  # replaced by its indicators ...
    assert {"Protocol_0", "Protocol_6", "Protocol_17"} <= set(cols)  # ... named as in Fig. 8
    assert "Dst Port" in cols  # still a feature (DEV-08)
    assert prep.one_hot == {"Protocol": ("Protocol_0", "Protocol_6", "Protocol_17")}
    ind = prep.x[["Protocol_0", "Protocol_6", "Protocol_17"]]
    assert set(np.unique(ind.to_numpy())) == {0.0, 1.0} and (ind.sum(axis=1) == 1).all()


def test_s2_has_no_nan_or_inf_and_no_metadata_reaches_the_matrix() -> None:
    ds = _cse_like()
    assert (~np.isfinite(ds.frame[ds.feature_columns()].to_numpy())).any()
    prep = prepare_s2(ds, _cfg(), seed=0)
    assert np.isfinite(prep.x.to_numpy()).all()
    assert prep.stages[-1].n < prep.stages[-2].n  # the filters dropped the non-finite rows
    assert not set(harness.forbidden_columns(ds)) & set(prep.x.columns)
    assert set(harness.forbidden_columns(ds)) == {
        "Timestamp",
        "source_file",
        "label",
        "attack_type",
        "attack_category",
    }


def test_a_numeric_column_is_left_alone_when_the_study_does_not_name_it() -> None:
    prep = prepare_s2(_cse_like(), _cfg(one_hot_columns=None), seed=0)
    assert "Protocol" in prep.x.columns and prep.one_hot == {}


def test_a_named_one_hot_column_that_is_not_a_feature_raises_not_skips() -> None:
    ds = _cse_like()
    with pytest.raises(ConfigError, match=r"one_hot_columns.*Proto"):
        prepare_s2(ds, _cfg(one_hot_columns=("Proto",)), seed=0)
    with pytest.raises(ConfigError, match="source_file"):  # metadata is not a feature
        prepare_s2(ds, _cfg(one_hot_columns=("source_file",)), seed=0)


def test_one_hot_names_are_recorded_by_the_encoder() -> None:
    enc = OneHotEncoder(["Protocol", "absent"]).fit(pd.DataFrame({"Protocol": [6.0, 17.0, 6.0]}))
    assert enc.encoded_names_ == {"Protocol": ("Protocol_6", "Protocol_17")}
    assert enc.skipped_columns_ == ("absent",)


def test_the_run_log_records_the_one_hot_codes_only_when_the_key_is_set() -> None:
    on = harness.run_paper_mode(_cse_like(), _cfg(), seed=0)
    payload = run_log_payload(on)
    assert payload["one_hot"] == {"Protocol": ["Protocol_0", "Protocol_6", "Protocol_17"]}
    json.dumps(payload, allow_nan=False)
    off = harness.run_paper_mode(make_dataset(), harness.PipelineConfig("s", 1.0, FAST, mi_k=5), 0)
    assert "one_hot" not in run_log_payload(off)


# ------------------------------------------------------------- the streaming S1 path (tiny files)
def _write_files(base: Path, per_file: int = 80) -> DatasetConfig:
    rng = np.random.default_rng(3)
    for k, name in enumerate(m.FILES):
        lines = [",".join(NAMES)]
        for _ in range(per_file):
            attack = rng.random() < 0.3
            label = "Bot" if attack else "Benign"
            cells = [
                "80" if attack else str(int(rng.integers(1, 60000))),
                str(int(rng.choice([0, 6, 17]))),
                "02/03/2018 08:47:38",
                f"{rng.normal() + attack:.6f}",
                f"{rng.normal():.6f}",
                *[str(k)] * 74,
                label,
            ]
            lines.append(",".join(cells))
        (base / name).write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    return DatasetConfig("cse_cic_ids2018", base, 0.5)


def _tiny_study(base: Path) -> StudyConfig:
    study = load_study_config(CONFIG)
    pipeline = dataclasses.replace(study.pipeline, sample_frac=0.5, mi_k=5, model_names=FAST)
    dataset = dataclasses.replace(study.dataset, raw_dir=base, sample_frac=0.5)
    return dataclasses.replace(study, dataset=dataset, pipeline=pipeline)


def test_streaming_s1_equals_the_in_memory_per_file_sample_and_s0_counts_come_from_the_stream(
    tmp_path: Path,
) -> None:
    cfg = _write_files(tmp_path)
    full = m.load(cfg, 0).frame
    ds = load_cse_cic_ids2018(
        cfg, frac=0.5, within_column="source_file", rounding="half_up", seeds=(0, 2), chunk_rows=7
    )
    assert isinstance(ds, PresampledDataset) and sorted(ds.s1_frames) == [0, 2]
    for seed in (0, 2):
        want = stratified_sample(
            full, "attack_category", 0.5, seed, within="source_file", rounding="half_up"
        )
        pd.testing.assert_frame_equal(ds.s1_for(seed), want.frame)
    assert ds.s0_rows == len(full)
    assert ds.s0_label_counts == {
        "0": int((full["label"] == 0).sum()),
        "1": int((full["label"] == 1).sum()),
    }
    assert ds.s0_category_counts == {
        str(k): int(v) for k, v in full["attack_category"].value_counts().sort_index().items() if v
    }
    assert ds.natural_positive_rate == pytest.approx(float(full["label"].mean()))


def test_the_presampled_frame_is_empty_but_has_the_real_feature_list(tmp_path: Path) -> None:
    cfg = _write_files(tmp_path)
    ds = load_cse_cic_ids2018(
        cfg, frac=0.5, within_column="source_file", rounding="half_up", seeds=(0,)
    )
    assert len(ds.frame) == 0  # S0 is never in memory
    assert ds.feature_columns() == m.load(cfg, 0).feature_columns()
    assert "Protocol" in ds.feature_columns() and "Dst Port" in ds.feature_columns()
    assert ds.metadata_columns == ("Timestamp", "source_file")  # what the loader marks (DEV-32)


def test_the_streamed_dataset_runs_the_real_pipeline_and_logs_stage_counts(tmp_path: Path) -> None:
    _write_files(tmp_path)
    study = _tiny_study(tmp_path)
    ds = load_study_dataset(study, tmp_path, seeds=(0, 1))
    assert isinstance(ds, PresampledDataset) and sorted(ds.s1_frames) == [0, 1]
    result = harness.run_paper_mode(ds, study.pipeline, 1)
    names = [s.stage for s in result.stages]
    assert names == ["S0", "S1", "S2", "S3", "S4_train", "S4_test"]
    assert result.stages[0].n == ds.s0_rows == 10 * 80
    assert result.stages[1].n == len(ds.s1_for(1))
    assert result.one_hot == {"Protocol": ("Protocol_0", "Protocol_6", "Protocol_17")}
    assert not result.not_run()
    honest = harness.run_honest_mode(ds, dataclasses.replace(study.pipeline, n_folds=3), 0, "U")
    assert len(honest.folds) == 3 and not honest.not_run()
    assert honest.stages[0].n == ds.s0_rows and honest.one_hot == result.one_hot


def test_a_seed_the_dataset_was_not_streamed_for_raises(tmp_path: Path) -> None:
    _write_files(tmp_path)
    study = _tiny_study(tmp_path)
    ds = load_study_dataset(study, tmp_path, seeds=(1,))
    with pytest.raises(ConfigError, match="not 0"):
        prepare_s2(ds, study.pipeline, 0)


def test_the_study_default_is_every_seed_it_names(tmp_path: Path) -> None:
    _write_files(tmp_path)
    ds = load_study_dataset(_tiny_study(tmp_path), tmp_path)
    assert isinstance(ds, PresampledDataset) and sorted(ds.s1_frames) == [0, 1, 2]


def test_a_different_sampling_or_a_restriction_is_refused(tmp_path: Path) -> None:
    _write_files(tmp_path)
    study = _tiny_study(tmp_path)
    ds = load_study_dataset(study, tmp_path, seeds=(0,))
    with pytest.raises(ConfigError, match="streamed with"):
        prepare_s2(ds, dataclasses.replace(study.pipeline, sample_frac=0.25), 0)
    with pytest.raises(ConfigError, match="streamed with"):
        prepare_s2(ds, dataclasses.replace(study.pipeline, rounding="half_even"), 0)
    with pytest.raises(ConfigError, match="keep_"):
        prepare_s2(ds, dataclasses.replace(study.pipeline, keep_categories=("Bot",)), 0)


def test_streaming_is_per_file_only_and_needs_a_seed(tmp_path: Path) -> None:
    cfg = _write_files(tmp_path)
    with pytest.raises(ConfigError, match="per file"):
        load_cse_cic_ids2018(cfg, frac=0.5, within_column=None, rounding="half_up", seeds=(0,))
    with pytest.raises(ConfigError, match="seed"):
        load_cse_cic_ids2018(
            cfg, frac=0.5, within_column="source_file", rounding="half_up", seeds=()
        )


def test_the_streaming_path_respects_max_memory_gib(tmp_path: Path) -> None:
    cfg = _write_files(tmp_path)
    tight = dataclasses.replace(cfg, max_memory_gib=0.001)
    assert check_chunk_memory(cfg, 1_000) == 1_000 * m.BYTES_PER_ROW * 2
    with pytest.raises(LoaderError, match="max_memory_gib=0.001"):
        load_cse_cic_ids2018(
            tight, frac=0.5, within_column="source_file", rounding="half_up", seeds=(0,)
        )
    # the default chunk of the real run is far below the 6 GiB the config allows
    assert check_chunk_memory(DatasetConfig("x", tmp_path, None), m.DEFAULT_CHUNK_ROWS) < 2**30


def test_an_unknown_dataset_still_has_no_loader() -> None:
    study = load_study_config(CONFIG)
    bogus = dataclasses.replace(study, dataset=dataclasses.replace(study.dataset, name="nope"))
    with pytest.raises(ConfigError, match="no loader"):
        load_study_dataset(bogus)


# ----------------------------------------------------------------------------- the disk guard
def _usage(monkeypatch: pytest.MonkeyPatch, free_gib: float) -> None:
    class U:
        total = 100 * 2**30
        used = 0
        free = int(free_gib * 2**30)

    monkeypatch.setattr(guard.shutil, "disk_usage", lambda _p: U)


def test_the_disk_guard_refuses_below_the_minimum_and_names_the_numbers(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _usage(monkeypatch, 1.5)
    with pytest.raises(guard.DiskSpaceError, match=r"1\.50 GiB.*minimum 2\.00 GiB"):
        guard.check_free_space(tmp_path / "logs")


def test_the_disk_guard_passes_logs_the_free_space_and_defaults_to_two_gib(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    assert guard.DEFAULT_MIN_FREE_GIB == 2.0
    _usage(monkeypatch, 2.0)  # exactly the minimum is enough
    with caplog.at_level("INFO"):
        assert guard.check_free_space(tmp_path) == pytest.approx(2.0)
    assert "free space on the output volume" in caplog.text and "2.00 GiB" in caplog.text


def test_the_disk_guard_is_configurable_and_can_only_inform(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _usage(monkeypatch, 5.0)
    assert guard.check_free_space(tmp_path, 4.0) == pytest.approx(5.0)
    with pytest.raises(guard.DiskSpaceError):
        guard.check_free_space(tmp_path, 6.0)
    assert guard.check_free_space(tmp_path, 6.0, enforce=False) == pytest.approx(5.0)
    with pytest.raises(ValueError, match="min_free_gib"):
        guard.check_free_space(tmp_path, -1.0)


def test_the_probe_is_the_nearest_existing_ancestor(tmp_path: Path) -> None:
    probe, free = guard.free_gib(tmp_path / "a" / "b" / "c")
    assert probe == tmp_path.resolve() and free > 0


def test_the_cli_refuses_on_low_disk_before_touching_data(tmp_path: Path) -> None:
    code = cli_main(
        [
            "--allow-dirty",
            "--min-free-gib",
            "1e12",
            "--out-dir",
            str(tmp_path / "out"),
            "--data-dir",
            str(tmp_path / "no_such_data"),
        ],
        root=tmp_path,
        default_config=CONFIG,
        description="t",
    )
    assert code == 3  # the guard fired; the missing data directory was never read
    assert not (tmp_path / "out").exists()


def test_stages_only_logs_the_free_space_but_is_never_refused(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    (tmp_path / "data").mkdir()
    _write_files(tmp_path / "data")
    cfg_path = tmp_path / "tiny.yaml"
    text = CONFIG.read_text("utf-8").replace("sample_frac: 0.002", "sample_frac: 0.5")
    cfg_path.write_text(text.replace("mi_k: 30", "mi_k: 5"), "utf-8")
    with caplog.at_level("INFO"):
        code = cli_main(
            [
                "--stages-only",
                "--min-free-gib",
                "1e12",
                "--config",
                str(cfg_path),
                "--data-dir",
                str(tmp_path / "data"),
                "--out-dir",
                str(tmp_path / "out"),
            ],
            root=tmp_path,
            default_config=CONFIG,
            description="t",
        )
    assert code == 0
    assert "free space on the output volume" in caplog.text
    assert "one-hot: {'Protocol': ('Protocol_0', 'Protocol_6', 'Protocol_17')}" in caplog.text


def test_the_run_script_documents_the_frozen_spec() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "run_cse_cic_ids2018", REPO / "scripts" / "run_cse_cic_ids2018.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    doc = module.__doc__ or ""
    for fragment in (
        "PRE-REGISTERED",
        "DEV-32",
        "STREAMED",
        "f = 0.002",
        "SAMPLE THEN",
        "CLEAN",
        "Protocol",
        "one_hot_columns",
        "FULL data",
        "TRAIN split only",
        "TRAIN fold only",
        "Timestamp",
        "10^8 libsvm",
        "RUN GUARD",
        "DISK GUARD",
        "--min-free-gib",
        "max_memory_gib",
        "No tuning",
    ):
        assert fragment in doc, fragment
    assert module.ROOT == REPO
