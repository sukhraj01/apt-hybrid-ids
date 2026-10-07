"""SHAP tables, provenance and figures from synthetic unit logs (DEV-36)."""

from __future__ import annotations

import copy
import csv
import json
from pathlib import Path
from typing import Any

import pytest
from bench_fixtures import config, make_dataset

from apt_ids.bench import harness
from apt_ids.bench.emit import emit_shap
from apt_ids.bench.figures import verify_sidecars
from apt_ids.bench.runlog import write_run_log
from apt_ids.bench.shap_cli import write_shap_log
from apt_ids.bench.shap_figures import FIG_NUMBER, build_shap_figures, figure_name
from apt_ids.bench.shap_tables import (
    NO_PORT,
    agreement_rows,
    load_shap_logs,
    summary_rows,
    verify_shap_provenance,
    write_shap_tables,
)
from apt_ids.bench.shap_units import SHAP_MODELS, run_shap_unit
from apt_ids.bench.study import StudyConfig
from apt_ids.bench.tables import TraceabilityError
from apt_ids.util.config import DatasetConfig

DS = make_dataset()
CFG = config(SHAP_MODELS, n_folds=3)
DATASETS_USED = ("nsl_kdd", "cic_ids2017")


def _study() -> StudyConfig:
    return StudyConfig(
        dataset=DatasetConfig(name="synthetic", raw_dir=Path("unused"), sample_frac=1.0),
        pipeline=CFG, paper_seeds=(0,), honest_seed=0, honest_arms=("U",),
    )  # fmt: skip


@pytest.fixture(scope="module")
def logs_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Four unit logs (two datasets x two modes); 'cic_ids2017' gets a port column in the matrix."""
    run_logs = tmp_path_factory.mktemp("runlogs")
    write_run_log(harness.run_paper_mode(DS, CFG, 0), run_logs)
    write_run_log(harness.run_honest_mode(DS, CFG, 0, "U"), run_logs)
    out = tmp_path_factory.mktemp("shaplogs")
    for run in ("paper-s0", "honest-U-s0"):
        base = run_shap_unit(_study(), DS, run, run_logs, sample_size=80)
        for ds in DATASETS_USED:
            p = copy.deepcopy(base)
            p["dataset"] = ds
            if ds == "cic_ids2017":
                for m in p["models"]:
                    col = m["ranking"][1]
                    m["port"] = {
                        "column": col, "in_model_matrix": True, "rank": 2,
                        "mean_abs_shap": m["mean_abs_shap"][col], "mi_rank_of_all_pearson_kept": 3,
                    }  # fmt: skip
            write_shap_log({**p, "environment": {}, "git": {}}, out)
    return out


def test_summary_rows_say_when_there_is_no_port_column(logs_dir: Path) -> None:
    rows = summary_rows(load_shap_logs(logs_dir))
    assert len(rows) == 8  # 2 datasets x 2 modes x 2 models
    nsl = [r for r in rows if r["dataset"] == "nsl_kdd"]
    assert all(r["port_rank"] == "" and r["port_note"].startswith(NO_PORT) for r in nsl)
    cic = [r for r in rows if r["dataset"] == "cic_ids2017"]
    assert all(r["port_rank"] == "2" and r["port_note"] == "" for r in cic)
    assert {r["output_space"] for r in rows if r["model"] == "random_forest"} == {"probability"}
    assert {r["output_space"] for r in rows if r["model"] == "xgboost"} == {"log-odds"}
    assert all(r["gate"] == "PASS" and r["additivity_ok"] == "True" for r in rows)


def test_agreement_is_between_the_two_modes_of_one_dataset_and_model(logs_dir: Path) -> None:
    rows = agreement_rows(load_shap_logs(logs_dir))
    assert len(rows) == 4
    for r in rows:
        assert 0 <= int(r["top5_overlap"]) <= 5 and int(r["top5_overlap"]) <= int(
            r["top10_overlap"]
        )
        # the same synthetic unit in both modes ranks identically only if the data did: bounds only
        assert r["spearman_n"] != "0"


def test_tables_are_written_and_re_derive_from_the_logs(logs_dir: Path, tmp_path: Path) -> None:
    out = tmp_path / "tables"
    written = {p.name for p in write_shap_tables(logs_dir, out)}
    expected = {"shap_summary.csv", "shap_summary.md", "shap_summary.tex", "shap_top10.csv"}
    expected |= {"shap_agreement.tex", "shap_all_features.csv", "shap_provenance.csv"}
    assert expected <= written
    assert verify_shap_provenance(out, logs_dir) > 100
    md = (out / "shap_summary.md").read_text()
    assert "never added" in md and "probability" in md and "log-odds" in md


def test_provenance_refuses_an_edited_table_a_changed_log_and_a_forged_row(
    logs_dir: Path, tmp_path: Path
) -> None:
    out, logs = tmp_path / "tables", tmp_path / "logs"
    logs.mkdir()
    for p in logs_dir.glob("shap_*.json"):
        (logs / p.name).write_bytes(p.read_bytes())
    write_shap_tables(logs, out)
    assert verify_shap_provenance(out, logs) > 0
    # 1. an edited table cell
    top = out / "shap_top10.csv"
    text = top.read_text()
    top.write_text(text.replace("random_forest", "random_forest ", 1))
    with pytest.raises(TraceabilityError, match="shap_top10.csv"):
        verify_shap_provenance(out, logs)
    top.write_text(text)
    # 2. a forged provenance row
    prov = out / "shap_provenance.csv"
    rows = list(csv.DictReader(prov.open()))
    rows[0]["text"] = "99"
    with prov.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with pytest.raises(TraceabilityError, match="provenance"):
        verify_shap_provenance(out, logs)
    # 3. a changed log: the re-derived tables no longer equal the committed ones
    write_shap_tables(logs, out)
    victim = sorted(logs.glob("shap_nsl_kdd_paper*"))[0]
    data: dict[str, Any] = json.loads(victim.read_text())
    data["models"][0]["mean_abs_shap"][data["models"][0]["ranking"][0]] += 0.5
    victim.write_text(json.dumps(data))
    with pytest.raises(TraceabilityError):
        verify_shap_provenance(out, logs)


def test_figures_are_numbered_labelled_and_traceable(logs_dir: Path, tmp_path: Path) -> None:
    out = tmp_path / "figs"
    paths = build_shap_figures(logs_dir, out)
    assert len(paths) == 2 * 2 * 2 * 2 * 3  # datasets x modes x models x {bar, swarm} x 3 files
    assert FIG_NUMBER == {
        "cse_cic_ids2018": "25",
        "cic_ids2017": "26",
        "nsl_kdd": "25x",
        "unsw_nb15": "26x",
    }
    name = figure_name("nsl_kdd", "bar", "paper_mode", "xgboost")
    assert name == "fig25x_shap_bar_nsl_kdd_paper_mode_xgboost"
    side = json.loads((out / f"{name}.json").read_text())
    assert "Extension (DEV-04" in side["title"] and "log-odds" in side["title"]
    assert "n explained = 80" in side["title"] and "seed 0" in side["title"]
    cic = json.loads((out / "fig26_shap_swarm_cic_ids2017_honest_U_random_forest.json").read_text())
    assert cic["title"].startswith("Fig. 26 equivalent") and "fold 0" in cic["title"]
    assert "probability" in cic["title"] and cic["sources"][0]["sha256"]
    assert verify_sidecars(out, logs_dir) == len(paths) // 3
    assert all(p.stat().st_size < 400_000 for p in paths)


def test_emit_shap_writes_everything_and_skips_without_logs(logs_dir: Path, tmp_path: Path) -> None:
    root = tmp_path / "root"
    logs = root / "results" / "logs"
    logs.mkdir(parents=True)
    assert emit_shap(root) == 0 and not (root / "results" / "tables").exists()
    for p in logs_dir.glob("shap_*.json"):
        (logs / p.name).write_bytes(p.read_bytes())
    assert emit_shap(root) == 4
    assert (root / "results" / "tables" / "shap_summary.csv").is_file()
    assert any((root / "results" / "figures").glob("fig26_shap_bar_*.png"))
