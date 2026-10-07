"""Tables 7-11 equivalents: layout, markers, and the provenance gate (DEV-34 items 1-4)."""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import pytest
from m7a_fixtures import DATASET_KEYS, build_logs, paper_results_md

from apt_ids.bench import tables
from apt_ids.bench.tables import (
    MODEL_ROWS,
    PANELS,
    TableCell,
    TraceabilityError,
    build_dataset_tables,
    parse_paper_rows,
    read_provenance,
    verify_provenance,
    write_tables,
)

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def world(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    root = tmp_path_factory.mktemp("m7a")
    logs = root / "logs"
    build_logs(logs, curves=False)
    md = root / "RESULTS.md"
    md.write_text(paper_results_md(), "utf-8")
    return logs, md


def test_rows_and_columns_follow_the_papers_order() -> None:
    assert [r[2] for r in MODEL_ROWS] == [
        "K-Nearest Neighbor", "Decision Tree", "SVM", "Random Forest", "XGBoost",
        "Gradient Boosting", "Kernel SVM", "AdaBoost", "Naive Bayes", "Logistic Regression",
        "Hybrid (RF+XGB)", "CNN", "ANN", "MLP",
    ]  # fmt: skip
    assert [c[2] for c in tables.METRIC_COLS] == [
        "Accuracy", "Precision", "Recall", "F1-score", "TNR", "FPR", "FNR",
    ]  # fmt: skip


def test_real_results_md_parses_to_the_56_paper_rows() -> None:
    rows = parse_paper_rows(REPO / "RESULTS.md")
    assert len(rows) == 56 and not any("prose" in k[1] for k in rows)
    aucs = tables.paper_auc_rows(rows)
    # hybrid on all four datasets, RF and KNN on CSE by figure number (the file's note on the
    # kernel-svm line is KNN's Fig. 14), nothing else
    assert set(aucs) == {(d, "hybrid_combo") for d in DATASET_KEYS} | {
        ("cse_cic_ids2018", "random_forest"),
        ("cse_cic_ids2018", "knn"),
    }
    assert aucs[("cse_cic_ids2018", "knn")][0] == 0.9840


def test_every_cell_traces_and_is_rederived(world: tuple[Path, Path]) -> None:
    logs, md = world
    cells = tables.all_cells(logs, md)
    assert len(cells) > 1000
    assert verify_provenance(cells, logs, md) > 800


def test_panels_hold_paper_and_measured_values_and_marks(world: tuple[Path, Path]) -> None:
    logs, md = world
    t = build_dataset_tables(logs, md, "unsw_nb15")
    assert t.get("paper_reported", "knn", "f1").markers == ("DEV-07",)
    assert t.get("paper_reported", "knn", "accuracy").markers == ()
    assert t.get("paper_reported", "decision_tree", "paper_auc").text == "n/a"
    assert t.get("paper_reported", "hybrid_combo", "paper_auc").markers == ("F1",)
    assert t.get("paper_mode", "decision_tree", "f1").n == 3  # three seeds
    assert t.get("honest_U", "decision_tree", "f1").n == 2  # the fixture's two folds
    absent = t.get("paper_mode", "cnn", "f1")  # not in the fixture's model list
    assert absent.text == "n/a" and absent.value is None
    assert t.get("paper_mode", "hybrid_combo", "roc_auc").markers == ("DEV-28",)
    prev = t.get("paper_reported", "*", "prevalence")
    assert prev.value == pytest.approx(760 / 1600)  # (tp + fn) / n of the paper's hybrid matrix
    assert t.get("paper_mode", "*", "prevalence").k == 3


def test_dev07_marks_only_the_two_unsw_cells(world: tuple[Path, Path]) -> None:
    logs, md = world
    marked = [
        (c.panel, c.dataset, c.model, c.metric)
        for c in tables.all_cells(logs, md)
        if "DEV-07" in c.markers
    ]
    assert sorted(set(marked)) == [
        ("paper_reported", "unsw_nb15", "knn", "f1"),
        ("paper_reported", "unsw_nb15", "logistic_regression", "f1"),
    ]
    assert tables.DEV07_CELLS == {
        ("unsw_nb15", "logistic_regression", "f1"),
        ("unsw_nb15", "knn", "f1"),
    }


def test_not_run_and_partial_cells(world: tuple[Path, Path], tmp_path: Path) -> None:
    logs, md = world
    out = tmp_path / "logs"
    out.mkdir()
    for p in logs.glob("run_nsl_kdd_*"):
        shutil.copy(p, out / p.name)
    for p in sorted(out.glob("run_nsl_kdd_honest_U*")):
        data = json.loads(p.read_text())
        for fold in data["folds"]:
            for m in fold["models"]:
                if m["model"] == "naive_bayes":
                    m["metrics"], m["status"], m["error"] = None, "NOT RUN", "IterationCap: x"
        p.write_text(json.dumps(data))
    for p in sorted(out.glob("run_nsl_kdd_honest_B*")):
        data = json.loads(p.read_text())
        for m in data["folds"][1]["models"]:
            if m["model"] == "decision_tree":
                m["metrics"], m["error"] = None, "boom"
        p.write_text(json.dumps(data))
    t = build_dataset_tables(out, md, "nsl_kdd")
    nr = t.get("honest_U", "naive_bayes", "f1")
    assert (nr.text, nr.value, nr.k, nr.n) == ("NOT RUN", None, 0, 2)
    part = t.get("honest_B", "decision_tree", "f1")
    assert part.k == 1 and part.n == 2 and part.shown.endswith("(1/2)")
    assert verify_provenance(t.cells, out, md) > 0


def test_changed_log_missing_log_or_edited_results_line_fails_the_build(
    world: tuple[Path, Path], tmp_path: Path
) -> None:
    logs, md = world
    cells = build_dataset_tables(logs, md, "nsl_kdd").cells
    work = tmp_path / "logs"
    shutil.copytree(logs, work)
    assert verify_provenance(cells, work, md) > 0
    victim = sorted(work.glob("run_nsl_kdd_paper_paper_seed0*"))[0]
    original = victim.read_text()
    victim.write_text(original.replace('"fit_seconds"', '"fit_seconds" ', 1))  # any byte change
    with pytest.raises(TraceabilityError, match="SHA-256"):
        verify_provenance(cells, work, md)
    victim.unlink()
    with pytest.raises(TraceabilityError, match="not found"):
        verify_provenance(cells, work, md)
    bad_md = tmp_path / "RESULTS.md"
    lines = md.read_text().splitlines()
    i = next(i for i, ln in enumerate(lines) if "detection/nsl-kdd" in ln and "acc=" in ln)
    lines[i] = lines[i].replace("acc=0.9", "acc=0.8", 1)
    bad_md.write_text("\n".join(lines) + "\n")
    with pytest.raises(TraceabilityError, match="RESULTS.md"):
        verify_provenance(cells, logs, bad_md)


def test_a_cell_whose_value_is_not_in_its_source_fails(world: tuple[Path, Path]) -> None:
    logs, md = world
    cells = build_dataset_tables(logs, md, "nsl_kdd").cells
    c = next(c for c in cells if c.panel == "honest_U" and c.value is not None)
    forged = TableCell(
        c.table, c.dataset, c.panel, c.model, c.metric, "99.99", 0.9999, c.std, c.k, c.n,
        c.markers, c.sources,
    )  # fmt: skip
    with pytest.raises(TraceabilityError, match="re-derived"):
        verify_provenance([forged], logs, md)
    unsourced = TableCell(
        c.table, c.dataset, c.panel, c.model, c.metric, c.text, c.value, c.std, c.k, c.n, (), ()
    )
    with pytest.raises(TraceabilityError, match="without a value or sources"):
        verify_provenance([unsourced], logs, md)
    typed = TableCell(c.table, c.dataset, c.panel, c.model, c.metric, "98.00", 0.98, None, 1, 1)
    with pytest.raises(TraceabilityError):
        verify_provenance([typed], logs, md)
    n_a_with_value = TableCell("7", "nsl_kdd", "paper_mode", "knn", "f1", "n/a", 0.5, None, 1, 1)
    with pytest.raises(TraceabilityError, match="carries a value"):
        verify_provenance([n_a_with_value], logs, md)


def test_trace_check_compares_at_the_printed_precision(world: tuple[Path, Path]) -> None:
    """DEV-36 item 1: a last-digit difference passes, a difference that changes the print fails."""
    logs, md = world
    cells = build_dataset_tables(logs, md, "nsl_kdd").cells
    c = next(c for c in cells if c.panel == "honest_U" and c.value is not None and c.std)
    assert c.std is not None and c.value is not None
    last_digit = TableCell(
        c.table, c.dataset, c.panel, c.model, c.metric, c.text,
        c.value + 1e-13, c.std * (1 + 1e-12), c.k, c.n, c.markers, c.sources,
    )  # fmt: skip
    assert last_digit.value != c.value and last_digit.std != c.std  # exact equality would refuse
    assert verify_provenance([last_digit], logs, md) == 1
    visible = TableCell(
        c.table, c.dataset, c.panel, c.model, c.metric, c.text, c.value + 1e-3, c.std,
        c.k, c.n, c.markers, c.sources,
    )  # fmt: skip
    with pytest.raises(TraceabilityError, match="re-derived"):
        verify_provenance([visible], logs, md)  # fails at the printed precision as well
    wrong_count = TableCell(
        c.table, c.dataset, c.panel, c.model, c.metric, c.text, c.value, c.std,
        c.k, c.n + 1, c.markers, c.sources,
    )  # fmt: skip
    with pytest.raises(TraceabilityError, match="re-derived"):
        verify_provenance([wrong_count], logs, md)  # counts stay exact


def test_write_tables_emits_md_tex_csv_and_provenance(
    world: tuple[Path, Path], tmp_path: Path
) -> None:
    logs, md = world
    out = tmp_path / "tables"
    written = write_tables(logs, md, out)
    names = {p.name for p in written}
    for number, slug in (
        ("7", "cse-cic-ids2018"),
        ("8", "cic-ids2017"),
        ("9", "nsl-kdd"),
        ("10", "unsw-nb15"),
    ):
        for ext in ("md", "tex", "csv"):
            assert f"table_{number}_{slug}.{ext}" in names
    assert {
        "table_11_hybrid_accuracy.md",
        "table_11_hybrid_accuracy.tex",
        "provenance.csv",
    } <= names
    md_text = (out / "table_10_unsw-nb15.md").read_text()
    for panel in PANELS:
        assert tables.PANEL_TITLE[panel] in md_text
    assert "[DEV-07]" in md_text
    assert "paper_auc (hard-label, F1)" in md_text
    tex = (out / "table_10_unsw-nb15.tex").read_text()
    assert r"\toprule" in tex and r"$\pm$" in tex and "±" not in tex
    rows = list(csv.DictReader((out / "table_10_unsw-nb15.csv").open()))
    assert {"paper_reported_mean", "paper_mode_mean", "honest_U_mean", "honest_B_status"} <= set(
        rows[0]
    )
    t11 = (out / "table_11_hybrid_accuracy.md").read_text()
    assert "third-party" in t11 and "hybrid_proba_avg" in t11
    # the written provenance reproduces from disk
    assert verify_provenance(read_provenance(out / "provenance.csv"), logs, md) > 800


def test_write_tables_refuses_when_a_source_disagrees_with_its_cells(
    world: tuple[Path, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    logs, md = world
    real = tables.all_cells

    def forged(logs_dir: Path, results_md: Path) -> list[TableCell]:
        cells = real(logs_dir, results_md)
        i = next(i for i, c in enumerate(cells) if c.panel == "paper_mode" and c.value is not None)
        c = cells[i]
        cells[i] = TableCell(
            c.table, c.dataset, c.panel, c.model, c.metric, "12.34", 0.1234, c.std, c.k, c.n,
            c.markers, c.sources,
        )  # fmt: skip
        return cells

    monkeypatch.setattr(tables, "all_cells", forged)
    out = tmp_path / "tables"
    with pytest.raises(TraceabilityError):
        write_tables(logs, md, out)
    assert not out.exists()  # nothing written


def test_committed_tables_trace_to_the_committed_logs() -> None:
    prov = REPO / "results" / "tables" / "provenance.csv"
    if not prov.is_file():
        pytest.skip("results/tables not built yet (M7a commit C builds it)")
    cells = read_provenance(prov)
    assert verify_provenance(cells, REPO / "results" / "logs", REPO / "RESULTS.md") > 2000
    by = {(c.table, c.dataset, c.panel, c.model, c.metric): c for c in cells}
    n_checked = 0
    for ds, (number, slug, _t) in tables.DATASETS.items():
        path = REPO / "results" / "tables" / f"table_{number}_{slug}.csv"
        for r in csv.DictReader(path.open()):
            for panel in PANELS:
                c = by[(number, ds, panel, r["model"], r["metric"])]
                shown = r[f"{panel}_mean"]
                assert (shown == "") == (c.value is None)
                if c.value is not None:
                    assert float(shown) == c.value
                    n_checked += 1
    assert n_checked > 1000
