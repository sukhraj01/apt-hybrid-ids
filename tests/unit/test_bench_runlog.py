"""Run-log writer, environment_info() and the study config loader (synthetic data only)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from bench_fixtures import config, make_dataset

from apt_ids.bench import harness
from apt_ids.bench.runlog import git_info, run_id, run_log_payload, write_run_log
from apt_ids.bench.study import load_study_config
from apt_ids.models.registry import PAPER_MODEL_NAMES
from apt_ids.util.config import ConfigError
from apt_ids.util.environment import (
    KEY_LIBRARIES,
    THREAD_ENV_VARS,
    environment_info,
    library_versions,
    torch_threads,
)
from apt_ids.util.serialization import config_hash

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def result() -> harness.RunResult:
    return harness.run_honest_mode(make_dataset(), config(n_folds=3), 0, "B")


def test_environment_info_records_python_platform_and_libraries() -> None:
    env = environment_info()
    assert env["python"].count(".") == 2
    assert set(env["libraries"]) == set(KEY_LIBRARIES)
    for lib in ("numpy", "pandas", "scikit-learn", "imbalanced-learn", "xgboost", "combo"):
        assert env["libraries"][lib], lib
    json.dumps(env, allow_nan=False)
    assert "node" not in env  # the host name is not recorded
    assert set(env["thread_env"]) == set(THREAD_ENV_VARS)


def test_library_versions_marks_a_missing_distribution_none() -> None:
    assert library_versions(("numpy", "definitely-not-installed-xyz")) == {
        "numpy": library_versions(("numpy",))["numpy"],
        "definitely-not-installed-xyz": None,
    }


def test_torch_threads_does_not_import_torch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(sys.modules, "torch", raising=False)
    assert torch_threads() is None
    assert "torch" not in sys.modules


def test_git_info_reports_commit_of_this_repo_and_none_outside(tmp_path: Path) -> None:
    info = git_info(REPO)
    assert isinstance(info["commit"], str) and len(info["commit"]) == 40
    assert isinstance(info["dirty"], bool)
    outside = git_info(tmp_path)
    assert outside == {"commit": None, "branch": None, "dirty": None}


def test_payload_has_every_field_the_brief_names(result: harness.RunResult) -> None:
    env = {"python": "x"}
    git = {"commit": "a" * 40, "branch": "main", "dirty": False}
    payload = run_log_payload(result, env, git)
    for key in (
        "config",
        "config_hash",
        "seed",
        "environment",
        "git",
        "seconds_total",
        "step_seconds",
        "stages",
        "folds",
        "summary",
        "not_run",
    ):
        assert key in payload, key
    assert (
        payload["config_hash"] == config_hash(payload["config"])
        and len(payload["config_hash"]) == 64
    )
    assert payload["environment"] == env and payload["git"] == git
    assert [s["stage"] for s in payload["stages"]] == ["S0", "S1", "S2"]
    assert len(payload["folds"]) == 3
    model = payload["folds"][0]["models"][0]
    assert model["status"] == "ok" and set(model["metrics"]["confusion"]) == {
        "tp",
        "tn",
        "fp",
        "fn",
    }
    assert payload["summary"]["decision_tree"]["f1"]["n"] == 3
    assert payload["folds"][0]["balance"]["n_after"]


def test_config_hash_is_machine_independent(result: harness.RunResult) -> None:
    assert "raw_dir" not in json.dumps(result.config)
    again = harness.run_honest_mode(make_dataset(), config(n_folds=3), 0, "B")
    assert again.config_hash == result.config_hash


def test_write_run_log_roundtrips_and_names_the_run(
    result: harness.RunResult, tmp_path: Path
) -> None:
    path = write_run_log(result, tmp_path / "logs", {"python": "x"}, {"commit": None})
    assert path.parent == tmp_path / "logs" and path.suffix == ".json"
    assert path.stem == run_id(result)
    assert path.stem == f"run_synthetic_honest_B_seed0_{result.config_hash[:16]}"
    loaded = json.loads(path.read_text("utf-8"))
    assert loaded["run_id"] == path.stem
    assert loaded["summary"] == json.loads(
        json.dumps(run_log_payload(result, {"python": "x"}, {"commit": None})["summary"])
    )


def test_not_run_is_logged_with_its_reason(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    real = harness.create

    def flaky(name: str, cfg: object, seed: int) -> object:
        if name == "naive_bayes":
            raise ValueError("nope")
        return real(name, cfg, seed)  # type: ignore[arg-type]

    monkeypatch.setattr(harness, "create", flaky)
    res = harness.run_paper_mode(make_dataset(), config(), 0)
    payload = json.loads(write_run_log(res, tmp_path, {}, {}).read_text("utf-8"))
    assert payload["not_run"] == {"naive_bayes": "ValueError: nope"}
    bad = [m for m in payload["folds"][0]["models"] if m["status"] == "NOT RUN"]
    assert len(bad) == 1 and bad[0]["metrics"] is None and bad[0]["error"] == "ValueError: nope"


# --------------------------------------------------------------------------- study config
def test_the_frozen_nsl_kdd_study_config_loads() -> None:
    study = load_study_config(REPO / "configs" / "nsl_kdd_m5.yaml")
    assert study.paper_seeds == (0, 1, 2) and study.honest_seed == 0
    assert study.honest_arms == ("U", "B")
    assert study.pipeline.sample_frac == 0.4 and study.pipeline.rounding == "half_up"
    assert study.pipeline.corr_threshold == 0.90 and study.pipeline.mi_k == 30
    assert study.pipeline.n_folds == 5 and study.pipeline.test_size == 0.3
    assert set(study.pipeline.model_names) == {*PAPER_MODEL_NAMES, "hybrid_proba_avg"}
    assert len(study.pipeline.model_names) == 15
    assert study.run_ids() == ("paper-s0", "paper-s1", "paper-s2", "honest-U-s0", "honest-B-s0")


def _write(tmp_path: Path, text: str) -> Path:
    p = tmp_path / "c.yaml"
    p.write_text(text, "utf-8")
    return p


def test_study_config_rejects_unknown_keys_and_models(tmp_path: Path) -> None:
    good = (REPO / "configs" / "nsl_kdd_m5.yaml").read_text("utf-8")
    with pytest.raises(ConfigError, match="unknown key"):
        load_study_config(_write(tmp_path, good + "tune: true\n"))
    with pytest.raises(ConfigError, match="not registered"):
        load_study_config(_write(tmp_path, good.replace("- knn", "- knnn")))
    with pytest.raises(ConfigError, match="honest_arms"):
        load_study_config(_write(tmp_path, good.replace("[U, B]", "[U, X]")))
    with pytest.raises(ConfigError, match="missing required"):
        load_study_config(_write(tmp_path, good.replace("paper_seeds: [0, 1, 2]\n", "")))


def test_run_script_is_importable_and_documents_the_frozen_spec(
    capsys: pytest.CaptureFixture[str],
) -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "run_nsl_kdd", REPO / "scripts" / "run_nsl_kdd.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    doc = module.__doc__ or ""
    for fragment in ("PRE-REGISTERED", "SMOTETomek", "TRAIN fold only", "no extra seeds"):
        assert fragment in doc, fragment
    with pytest.raises(SystemExit) as exc:
        module.main(["--help"])
    assert exc.value.code == 0
    assert "--stages-only" in capsys.readouterr().out
