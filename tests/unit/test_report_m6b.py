"""scripts/report_m6b.py and bench/m6b_report.py end to end on synthetic unit logs (DEV-33)."""

from __future__ import annotations

import dataclasses
import importlib.util
from pathlib import Path
from types import ModuleType

import pytest
from bench_fixtures import FAST, config, make_dataset, make_spec

from apt_ids.bench import analysis, harness, m6b_report
from apt_ids.bench.ablation import run_unit, write_unit_log
from apt_ids.bench.runlog import write_run_log

REPO = Path(__file__).resolve().parents[2]
CLEAN = {"commit": "abc", "branch": "m", "dirty": False}
RESULTS_HEAD = (
    "2023-06-26 | detection/nsl-kdd | hybrid-rf-xgb        | acc=0.9924 prec=0.9928 rec=0.9909 "
    "f1=0.9918 tnr=0.9938 fpr=0.0062 fnr=0.0091 auc=0.9923 | paper_reported | — | Table 9\n"
)


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("report_m6b", REPO / "scripts" / "report_m6b.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def logs_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    d = tmp_path_factory.mktemp("logs")
    ds, cfg = make_dataset(), config(models=FAST)
    spec = make_spec(FAST, name="nsl_kdd")
    for variant in ("main", "ablation"):
        for seed in (0, 1):
            result = run_unit(ds, cfg, spec, "nsl_kdd", variant, seed)  # type: ignore[arg-type]
            write_unit_log(result, d, {"platform": "test"}, CLEAN)
    cfg_h = config(models=("hybrid_combo", "hybrid_proba_avg"))
    m5 = [
        harness.run_paper_mode(ds, cfg_h, 0),
        harness.run_honest_mode(ds, config(models=FAST), 0, "U"),
        harness.run_honest_mode(ds, config(models=FAST), 0, "B"),
    ]
    for r in m5:
        write_run_log(dataclasses.replace(r, dataset="nsl_kdd"), d, {}, CLEAN)
    (d / "RESULTS.md").write_text(RESULTS_HEAD, "utf-8")
    return d


def test_report_writes_every_csv_and_the_markdown(logs_dir: Path, tmp_path: Path) -> None:
    out, md = tmp_path / "analysis", tmp_path / "t.md"
    rc = _script().main(
        [
            "--logs-dir", str(logs_dir), "--m5-logs", str(logs_dir), "--out-dir", str(out),
            "--markdown-out", str(md), "--results-md", str(logs_dir / "RESULTS.md"),
        ]
    )  # fmt: skip
    assert rc == 0
    names = {p.name for p in out.glob("*.csv")}
    assert {
        "m6b_levels.csv", "m6b_decomposition.csv", "m6b_ablation_with_minus_without.csv",
        "m6b_prevalence_sanity.csv", "m6b_mi_top10_h0.csv", "m6b_wall_seconds.csv",
        "m6b_mi_top10_h0_seed0_fold0.csv",
        "m6b_not_run.csv", "m6b_resample_vs_m5_paper_mode.csv", "m6b_crosscheck_vs_m5.csv",
        "m6b_hybrid_comparison.csv",
    } <= names  # fmt: skip
    text = md.read_text("utf-8")
    assert "L*(V_all)" in text and "D_leak" in text and "port alone (H0)" in text
    assert "paper_auc" not in text
    decomp = (out / "m6b_decomposition.csv").read_text("utf-8").splitlines()
    assert decomp[0] == "dataset,model,quantity,metric,n_units,mean,std,n_positive"
    assert len(decomp) == 1 + len(FAST) * 4 * 4  # models x quantities x metrics
    cross = (out / "m6b_crosscheck_vs_m5.csv").read_text("utf-8").splitlines()
    assert len(cross) == 1 + 2 * len(FAST)
    assert all(float(row.split(",")[3]) < 1e-9 for row in cross[1:])  # same frame: no deviation
    resample = (out / "m6b_resample_vs_m5_paper_mode.csv").read_text("utf-8").splitlines()
    assert resample[1].endswith(",True")  # seed 0: S3 n, synthetic and links equal paper-s0


def test_results_lines_cover_arms_decomposition_and_misc(logs_dir: Path) -> None:
    logs = analysis.load_unit_logs(logs_dir)
    index = analysis.build_index(logs)
    lines = m6b_report.results_lines(logs, index, "nsl_kdd", "2026-10-06")
    assert all(" | measured | " in line for line in lines)
    assert sum("M6b main H0 " in line for line in lines) == len(FAST)
    assert sum("M6b ablation H0_port_only " in line for line in lines) == 2  # decision_tree, NB
    assert sum("M6b decomposition" in line for line in lines) == len(FAST)
    assert any("natural[f1=" in line and "P[f1=" in line for line in lines)
    assert not any("paper_auc" in line for line in lines)


def test_ablation_lines_are_one_per_model_plus_the_headline(logs_dir: Path) -> None:
    logs = analysis.load_unit_logs(logs_dir)
    index = analysis.build_index(logs)
    lines = m6b_report.ablation_lines(logs, index, "nsl_kdd", "2026-10-06")
    assert len(lines) == len(FAST) + len(analysis.ABLATION_CELLS)
    assert all(" | measured | " in line for line in lines)
    assert sum("headline" in line for line in lines) == len(analysis.ABLATION_CELLS)
    assert m6b_report.ablation_lines(logs, index, "unsw_nb15", "2026-10-06") == []


def test_append_refuses_dirty_logs(logs_dir: Path, tmp_path: Path) -> None:
    d = tmp_path / "dirty"
    d.mkdir()
    result = run_unit(
        make_dataset(),
        config(models=FAST),
        make_spec(FAST, name="nsl_kdd"),
        "nsl_kdd",
        "main",
        0,
        counts_only=True,
    )
    write_unit_log(result, d, {}, {"commit": "abc", "dirty": True})
    rc = _script().main(
        ["--logs-dir", str(d), "--out-dir", str(tmp_path / "o"), "--append-results"]
    )
    assert rc == 2
