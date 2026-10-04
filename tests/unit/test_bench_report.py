"""bench.report: RESULTS lines, paper_reported parsing and the gap table on synthetic logs."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from bench_fixtures import config, make_dataset

from apt_ids.bench import harness
from apt_ids.bench.report import (
    gap_rows,
    gap_table_markdown,
    group_logs,
    load_logs,
    mi_rank_of,
    mi_top,
    paper_reported,
    results_lines,
    surviving_columns,
)
from apt_ids.bench.runlog import write_run_log

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def logs(tmp_path_factory: pytest.TempPathFactory) -> list[dict[str, object]]:
    d = tmp_path_factory.mktemp("logs")
    ds, cfg = make_dataset(), config(("decision_tree", "hybrid_combo"), n_folds=3)
    for seed in (0, 1):
        write_run_log(harness.run_paper_mode(ds, cfg, seed), d, {}, {})
    for arm in ("U", "B"):
        write_run_log(harness.run_honest_mode(ds, cfg, 0, arm), d, {}, {})  # type: ignore[arg-type]
    return load_logs(d, "synthetic")  # type: ignore[return-value]


def test_logs_group_into_paper_and_the_two_arms(logs: list[dict[str, object]]) -> None:
    g = group_logs(logs)  # type: ignore[arg-type]
    assert [len(g[k]) for k in ("paper", "honest-U", "honest-B")] == [2, 1, 1]


def test_results_lines_one_per_group_and_model_with_run_ids(logs: list[dict[str, object]]) -> None:
    lines = results_lines(logs, "synthetic", "2026-10-03")  # type: ignore[arg-type]
    assert len(lines) == 3 * 2
    paper_line = next(ln for ln in lines if "decision_tree paper_mode" in ln)
    assert paper_line.count("run_synthetic_paper_paper_seed") == 2 and "+" in paper_line
    assert "| measured |" in paper_line and "f1=" in paper_line and "±" in paper_line
    combo = next(ln for ln in lines if "hybrid_combo honest_mode arm U" in ln)
    assert "F1/DEV-28" in combo
    for ln in lines:
        assert len(ln.split(" | ")) == 7  # the RESULTS.md column contract


def test_paper_reported_parses_the_real_table_9() -> None:
    rep = paper_reported(REPO / "RESULTS.md", "nsl-kdd")
    assert rep["random-forest"]["f1"] == pytest.approx(0.9908)
    assert rep["hybrid-rf-xgb"]["f1"] == pytest.approx(0.9918)
    assert "random-forest-prose" not in rep and len(rep) == 14


def test_gap_table_has_one_row_per_model_and_keeps_aucs_apart(
    logs: list[dict[str, object]],
) -> None:
    rows = gap_rows(logs, {"decision-tree": {"f1": 0.9876}, "hybrid-rf-xgb": {"f1": 0.9918}})  # type: ignore[arg-type]
    table = gap_table_markdown(rows)
    assert table.count("\n") == 1 + 2  # header, separator, two models
    assert "paper_auc (hard-label, F1)" in table and "roc_auc U" in table
    first = next(r for r in rows if r["model"] == "decision_tree")
    assert first["paper_reported_f1"] == 0.9876
    assert json.dumps(first["paper"]["f1"].as_dict())


def test_a_model_not_run_in_some_folds_shows_its_converged_fold_count(
    logs: list[dict[str, object]],
) -> None:
    import copy

    patched = copy.deepcopy(logs)
    arm_u = next(lg for lg in patched if lg["mode"] == "honest" and lg["arm"] == "U")
    reason = "SvcNotConverged: libsvm did not converge within 10^8 iterations (seed 0)"
    for fold in arm_u["folds"][:1]:  # type: ignore[index]
        for m in fold["models"]:
            if m["model"] == "decision_tree":
                m.update(status="NOT RUN", error=reason, metrics=None)
    lines = results_lines(patched, "synthetic", "2026-10-03")  # type: ignore[arg-type]
    line = next(ln for ln in lines if "decision_tree honest_mode arm U" in ln)
    assert "converged 2/3 folds; NOT RUN in 1: " + reason in line
    row = next(r for r in gap_rows(patched, {}) if r["model"] == "decision_tree")  # type: ignore[arg-type]
    table = gap_table_markdown([row])
    assert "(2/3 folds)" in table


def test_mi_top_reads_the_ranking_best_first_from_the_run_log(
    logs: list[dict[str, object]],
) -> None:
    log = group_logs(logs)["paper"][0]  # type: ignore[arg-type]
    top = mi_top(log, 3)  # type: ignore[arg-type]
    assert [r for r, _, _ in top] == [1, 2, 3]
    scores = [v for _, _, v in top]
    assert scores == sorted(scores, reverse=True)
    names = [n for n, _ in log["folds"][0]["features"]["mi_ranking"]]  # type: ignore[index]
    assert [n for _, n, _ in top] == names[:3]
    assert mi_rank_of(log, names[1]) == (2, len(names))  # type: ignore[arg-type]
    assert mi_rank_of(log, "no_such_column") is None  # type: ignore[arg-type]
    assert surviving_columns(log, "f") == [n for n in names if n.startswith("f")]  # type: ignore[arg-type]


def test_a_log_without_a_ranking_gives_an_empty_top_list() -> None:
    old = {"folds": [{"features": {"n_input": 3, "pearson_dropped": [], "selected": []}}]}
    assert mi_top(old) == [] and mi_rank_of(old, "x") is None and surviving_columns(old, "x") == []
