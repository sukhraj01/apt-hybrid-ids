"""M5b: the dataset-as-config generalization, the UNSW study spec and the run guard (DEV-30)."""

from __future__ import annotations

import dataclasses
import importlib.util
import json
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest
from bench_fixtures import FAST, config, make_dataset
from test_unsw_nb15 import _partition_line, _write

from apt_ids.bench import harness
from apt_ids.bench.cli import main as cli_main
from apt_ids.bench.guard import DirtyTreeError, require_clean_tree
from apt_ids.bench.harness import forbidden_columns, prepare_s2, run_config_dict
from apt_ids.bench.loaders import load_study_dataset
from apt_ids.bench.report import DirtyLogError, attack_share_of_test_sets, require_clean_logs
from apt_ids.bench.runlog import run_log_payload, write_run_log
from apt_ids.bench.study import load_study_config
from apt_ids.data import unsw_nb15 as u
from apt_ids.models.registry import PAPER_MODEL_NAMES, ModelConfig
from apt_ids.preprocess.rows import restrict_rows
from apt_ids.util.config import ConfigError
from apt_ids.util.serialization import config_hash

REPO = Path(__file__).resolve().parents[2]
NSL_LOGS = sorted((REPO / "results" / "logs").glob("run_nsl_kdd_*.json"))
SEVEN = ("Generic", "Normal", "Exploits", "DoS", "Fuzzers", "Reconnaissance", "Analysis")


# ------------------------------------------------------- NSL-KDD still resolves to the frozen spec
def test_the_five_committed_nsl_kdd_logs_are_present() -> None:
    assert len(NSL_LOGS) == 5


@pytest.mark.parametrize("log_path", NSL_LOGS, ids=lambda p: p.stem[:40])
def test_nsl_kdd_config_hash_is_unchanged_by_the_generalization(log_path: Path) -> None:
    """Rebuild each committed run's hashed config from the study YAML: same hash, to the bit."""
    log = json.loads(log_path.read_text("utf-8"))
    study = load_study_config(REPO / "configs" / "nsl_kdd_m5.yaml")
    model_cfg = ModelConfig(
        n_jobs=study.pipeline.n_jobs,
        forbidden_columns=tuple(log["config"]["model_config"]["forbidden_columns"]),
    )
    rebuilt = run_config_dict(study.pipeline, log["mode"], log["arm"], log["seed"], model_cfg)
    assert json.loads(json.dumps(rebuilt)) == log["config"]  # tuples vs JSON lists
    assert config_hash(rebuilt) == log["config_hash"]
    assert "keep_source_files" not in rebuilt["pipeline"]
    assert "keep_categories" not in rebuilt["pipeline"]


def test_nsl_kdd_study_still_samples() -> None:
    study = load_study_config(REPO / "configs" / "nsl_kdd_m5.yaml")
    assert study.pipeline.sample_frac == 0.4 and study.pipeline.within_column == "source_file"
    assert study.pipeline.keep_source_files is None and study.pipeline.keep_categories is None


# --------------------------------------------------------------------------- the UNSW study spec
def test_the_frozen_unsw_study_config_loads() -> None:
    study = load_study_config(REPO / "configs" / "unsw_nb15_m5.yaml")
    assert study.dataset.name == "unsw_nb15" and study.dataset.source == "partition"
    assert study.dataset.sample_frac is None and study.pipeline.sample_frac is None
    assert study.pipeline.keep_source_files == ("UNSW_NB15_testing-set",)
    assert study.pipeline.keep_categories == SEVEN
    assert study.pipeline.corr_threshold == 0.90 and study.pipeline.mi_k == 30
    assert study.pipeline.test_size == 0.3 and study.pipeline.n_folds == 5
    assert study.paper_seeds == (0, 1, 2) and study.honest_seed == 0
    assert study.honest_arms == ("U", "B")
    assert set(study.pipeline.model_names) == {*PAPER_MODEL_NAMES, "hybrid_proba_avg"}
    assert len(study.pipeline.model_names) == 15
    assert study.run_ids() == ("paper-s0", "paper-s1", "paper-s2", "honest-U-s0", "honest-B-s0")


def _write_yaml(tmp_path: Path, text: str) -> Path:
    p = tmp_path / "c.yaml"
    p.write_text(text, "utf-8")
    return p


def test_sampling_flag_and_sample_frac_must_agree(tmp_path: Path) -> None:
    unsw = (REPO / "configs" / "unsw_nb15_m5.yaml").read_text("utf-8")
    with pytest.raises(ConfigError, match="must be null when sampling is false"):
        load_study_config(
            _write_yaml(tmp_path, unsw.replace("sample_frac: null", "sample_frac: 0.4"))
        )
    with pytest.raises(ConfigError, match="required for a study with sampling"):
        load_study_config(_write_yaml(tmp_path, unsw.replace("sampling: false", "sampling: true")))
    with pytest.raises(ConfigError, match="sampling: must be true or false"):
        load_study_config(_write_yaml(tmp_path, unsw.replace("sampling: false", "sampling: no_")))


def test_restriction_lists_must_be_non_empty_distinct_names(tmp_path: Path) -> None:
    unsw = (REPO / "configs" / "unsw_nb15_m5.yaml").read_text("utf-8")
    dup = unsw.replace("  - Normal\n", "  - Generic\n", 1)
    with pytest.raises(ConfigError, match="keep_categories"):
        load_study_config(_write_yaml(tmp_path, dup))
    empty = unsw.replace("  - UNSW_NB15_testing-set\n", "").replace(
        "keep_source_files:", "keep_source_files: []\nignored:"
    )
    with pytest.raises(ConfigError):
        load_study_config(_write_yaml(tmp_path, empty))


def test_unknown_dataset_name_has_no_loader() -> None:
    study = load_study_config(REPO / "configs" / "unsw_nb15_m5.yaml")
    bad = dataclasses.replace(study, dataset=dataclasses.replace(study.dataset, name="nope"))
    with pytest.raises(ConfigError, match="no loader"):
        load_study_dataset(bad)


# ------------------------------------------------------------------------------ restrict_rows
def test_restrict_rows_keeps_listed_values_in_order_and_reports() -> None:
    frame = pd.DataFrame({"c": ["a", "b", "c", "b"], "v": [1, 2, 3, 4]}, index=[10, 11, 12, 13])
    res = restrict_rows(frame, "c", ["b", "a"])
    assert list(res.frame.index) == [10, 11, 13] and res.dropped("restrict:c") == 1


def test_restrict_rows_rejects_a_name_that_never_occurs() -> None:
    frame = pd.DataFrame({"c": ["a", "b"]})
    with pytest.raises(ValueError, match="no row equal to"):
        restrict_rows(frame, "c", ["a", "Backdor"])
    with pytest.raises(KeyError):
        restrict_rows(frame, "missing", ["a"])


def test_restrict_rows_can_leave_nothing_but_never_silently_for_a_typo() -> None:
    res = restrict_rows(pd.DataFrame({"c": ["a"]}), "c", ["a"])
    assert len(res.frame) == 1 and res.dropped("restrict:c") == 0


# ---------------------------------------- harness: restriction, no sampling, UNSW-shaped metadata
def test_restriction_and_no_sampling_stage_counts() -> None:
    ds = make_dataset(400)
    cfg = config(sample_frac=None, keep_source_files=("A",), keep_categories=("atk_a", "normal"))
    prep = prepare_s2(ds, cfg, 0)
    stages = {s.stage: s for s in prep.stages}
    assert list(stages) == ["S0", "S0_restricted", "S1", "S2"]
    frame = ds.frame
    keep = frame["source_file"].eq("A") & frame["category"].isin(["atk_a", "normal"])
    assert stages["S0"].n == len(frame) and stages["S0_restricted"].n == int(keep.sum())
    assert stages["S1"].n == stages["S0_restricted"].n  # no sampling step: S1 equals its input
    cats = stages["S2"].category_counts
    assert cats is not None and set(cats) <= {"atk_a", "normal"}


def test_sampling_off_never_calls_the_sampler(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*a: Any, **k: Any) -> Any:
        raise AssertionError("the sampler must not run when sample_frac is None")

    monkeypatch.setattr(harness, "stratified_sample", boom)
    prepare_s2(make_dataset(200), config(sample_frac=None), 0)


def test_unset_restrictions_leave_the_stage_list_and_the_hash_alone() -> None:
    ds, cfg = make_dataset(200), config()
    assert [s.stage for s in prepare_s2(ds, cfg, 0).stages] == ["S0", "S1", "S2"]
    d = run_config_dict(cfg, "paper", "paper", 0, ModelConfig())
    assert "keep_source_files" not in d["pipeline"]
    restricted = dataclasses.replace(cfg, keep_source_files=("A",))
    d2 = run_config_dict(restricted, "paper", "paper", 0, ModelConfig())
    assert d2["pipeline"]["keep_source_files"] == ("A",)
    assert config_hash(d) != config_hash(d2)


def _unsw_partition(tmp: Path, n: int = 240) -> Path:
    """A synthetic partition dir with varied numerics, all ten categories, in both files."""
    rng = np.random.RandomState(0)
    cats = ["Normal", "Generic", "Exploits", "DoS", "Fuzzers", "Reconnaissance", "Analysis"]
    extra = ["Backdoor", "Shellcode", "Worms"]
    header = ",".join(u.PARTITION_COLUMNS)
    k = 0
    for name in u.PARTITION_FILES:
        lines = [header]
        for i in range(n):
            k += 1
            cat = (cats + extra)[i % 10]
            label = 0 if cat == "Normal" else 1
            lines.append(
                _partition_line(
                    k,
                    cat,
                    label,
                    spkts=str(int(rng.randint(1, 500))),
                    sbytes=str(int(rng.randint(1, 5000) + 3000 * label)),
                    dur=f"{rng.rand():.6f}",
                    proto=["tcp", "udp", "arp"][int(rng.randint(3))],
                    state=["FIN", "CON", "INT"][int(rng.randint(3))],
                )
            )
        _write(tmp / name, lines, bom=True)
    return tmp


def test_unsw_metadata_and_labels_are_forbidden_and_never_in_the_model_matrix(
    tmp_path: Path,
) -> None:
    """The real loader + the real UNSW study config on synthetic partition files (DEV-30, 3)."""
    study = load_study_config(REPO / "configs" / "unsw_nb15_m5.yaml")
    ds = load_study_dataset(study, _unsw_partition(tmp_path))
    assert set(forbidden_columns(ds)) == {
        "source_file",
        "id",
        "label",
        "attack_category",
        "attack_type",
    }
    cfg = dataclasses.replace(study.pipeline, model_names=FAST, mi_k=5)
    prep = prepare_s2(ds, cfg, 0)
    forbidden = set(forbidden_columns(ds))
    assert forbidden.isdisjoint(prep.x.columns)
    assert all(c in set(ds.feature_columns()) or "_" in c for c in prep.x.columns)
    stages = {s.stage: s for s in prep.stages}
    assert stages["S0"].n == 480
    assert stages["S0_restricted"].n == 168  # the test file only, 7 of 10 categories (24 x 7)
    cats = stages["S0_restricted"].category_counts
    assert cats is not None and set(cats) == set(SEVEN)
    assert stages["S1"].n == stages["S0_restricted"].n
    for run in (harness.run_paper_mode(ds, cfg, 0), harness.run_honest_mode(ds, cfg, 0, "U")):
        assert not run.not_run()


# ----------------------------------------------------------------------------------- run guard
def _git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=root,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    (root / "a.txt").write_text("x", "utf-8")
    _git(root, "add", "a.txt")
    _git(root, "commit", "-q", "-m", "init")
    return root


def test_guard_accepts_a_clean_tree(repo: Path) -> None:
    info = require_clean_tree(repo)
    assert info["dirty"] is False and info["commit"]


def test_guard_refuses_a_modified_or_untracked_tree(repo: Path) -> None:
    (repo / "a.txt").write_text("changed", "utf-8")
    with pytest.raises(DirtyTreeError, match="dirty"):
        require_clean_tree(repo)
    _git(repo, "checkout", "--", "a.txt")
    require_clean_tree(repo)
    (repo / "new.txt").write_text("y", "utf-8")
    with pytest.raises(DirtyTreeError):
        require_clean_tree(repo)


def test_guard_allow_dirty_runs_but_reports_dirty(repo: Path) -> None:
    (repo / "a.txt").write_text("changed", "utf-8")
    assert require_clean_tree(repo, allow_dirty=True)["dirty"] is True


def test_guard_treats_an_unreadable_git_state_as_dirty(tmp_path: Path) -> None:
    plain = tmp_path / "not_a_repo"
    plain.mkdir()
    with pytest.raises(DirtyTreeError, match="unknown"):
        require_clean_tree(plain)


def test_cli_refuses_to_run_models_on_a_dirty_tree_before_loading_data(repo: Path) -> None:
    (repo / "a.txt").write_text("changed", "utf-8")
    code = cli_main(
        ["--data-dir", str(repo / "no_such_data")],
        root=repo,
        default_config=REPO / "configs" / "unsw_nb15_m5.yaml",
        description="t",
    )
    assert code == 2  # the guard fired; the missing data directory was never touched


def test_the_unsw_script_exposes_the_guard_and_documents_the_frozen_spec(
    capsys: pytest.CaptureFixture[str],
) -> None:
    spec = importlib.util.spec_from_file_location(
        "run_unsw_nb15", REPO / "scripts" / "run_unsw_nb15.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    doc = module.__doc__ or ""
    for fragment in (
        "PRE-REGISTERED",
        "TABLE 6 IS NOT REPRODUCED",
        "NO\n    sampling step",
        "UNSW_NB15_testing-set",
        "TRAIN fold only",
        "RUN GUARD",
        "no extra seeds",
    ):
        assert fragment in doc, fragment
    with pytest.raises(SystemExit) as exc:
        module.main(["--help"])
    assert exc.value.code == 0
    assert "--allow-dirty" in capsys.readouterr().out


# ------------------------------------- reports refuse logs that were not made from a clean tree
def _log(dirty: bool | None) -> dict[str, Any]:
    result = harness.run_paper_mode(make_dataset(150), config(), 0)
    git = {"commit": "abc", "branch": "main", "dirty": dirty}
    return run_log_payload(result, {}, git)


@pytest.mark.parametrize("dirty", [True, None])
def test_report_refuses_logs_from_a_dirty_or_unknown_tree(dirty: bool | None) -> None:
    with pytest.raises(DirtyLogError):
        require_clean_logs([_log(False), _log(dirty)])


def test_report_accepts_clean_logs_and_computes_test_prevalence() -> None:
    logs = [_log(False)]
    require_clean_logs(logs)
    share = attack_share_of_test_sets(logs)
    counts = logs[0]["folds"][0]["test_label_counts"]
    assert share == counts["1"] / (counts["0"] + counts["1"])


def test_report_script_refuses_a_dirty_log_directory(tmp_path: Path) -> None:
    spec = importlib.util.spec_from_file_location(
        "report_study", REPO / "scripts" / "report_study.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = harness.run_paper_mode(make_dataset(150), config(), 0)
    result = dataclasses.replace(result, dataset="unsw_nb15")
    write_run_log(result, tmp_path, {}, {"commit": "abc", "branch": "m", "dirty": True})
    results_md = tmp_path / "RESULTS.md"
    results_md.write_text("# r\n", "utf-8")
    code = module.main(
        [
            "--dataset", "unsw_nb15", "--logs", str(tmp_path), "--results", str(results_md),
            "--date", "2026-10-03", "--append-results",
        ]
    )  # fmt: skip
    assert code == 2 and results_md.read_text("utf-8") == "# r\n"  # nothing appended
