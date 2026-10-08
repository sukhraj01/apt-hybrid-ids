"""docs_blocks: generated regions of the M8 documents, on synthetic inputs (DEV-37)."""

from __future__ import annotations

import csv
import shutil
import subprocess
from pathlib import Path

import pytest

from apt_ids.bench import docs_blocks as db

HYBRIDS = {
    "cse-cic-ids2018": (7631, 7783, 41, 128),
    "cic-ids2017": (13410, 13283, 16, 7),
    "nsl-kdd": (7958, 9243, 58, 73),
    "unsw-nb15": (7022, 5390, 301, 68),
}


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def results_md(extra: list[str] | None = None) -> str:
    lines = ["# Results Log", ""]
    for slug, (tp, tn, fp, fn) in HYBRIDS.items():
        acc = (tp + tn) / (tp + tn + fp + fn)
        rec, tnr = tp / (tp + fn), tn / (tn + fp)
        prec = tp / (tp + fp)
        f1 = 2 * prec * rec / (prec + rec)
        lines.append(
            f"2023-06-26 | detection/{slug} | hybrid-rf-xgb        | acc={acc:.4f} prec={prec:.4f} "
            f"rec={rec:.4f} f1={f1:.4f} tnr={tnr:.4f} fpr={1 - tnr:.4f} fnr={1 - rec:.4f} "
            f"auc={(rec + tnr) / 2:.4f} tp={tp} tn={tn} fp={fp} fn={fn} "
            "| paper_reported | — | Table"
        )
    lines += extra or []
    return "\n".join(lines) + "\n"


def paper_line(
    slug: str, model: str, acc: float, prec: float, rec: float, f1: float, tnr: float
) -> str:
    return (
        f"2023-06-26 | detection/{slug} | {model:<20} | acc={acc} prec={prec} rec={rec} f1={f1} "
        f"tnr={tnr} fpr={1 - tnr:.4f} fnr={1 - rec:.4f} | paper_reported | — | Table 10"
    )


# ------------------------------------------------------------------------------ machinery
def test_find_replace_and_stale_round_trip(tmp_path: Path) -> None:
    (tmp_path / "results" / "figures").mkdir(parents=True)
    (tmp_path / "results" / "figures" / "fig03_a.png").write_bytes(b"x")
    text = "intro\n\n<!-- GEN:figures -->\nold\n<!-- /GEN:figures -->\n\nouttro\n"
    blocks = db.find_blocks(text)
    assert [b.name for b in blocks] == ["figures"] and blocks[0].params == {}
    assert db.stale_blocks(text, tmp_path) == ["figures"]
    fresh = db.replace_blocks(text, tmp_path)
    assert "fig03" in fresh and "intro" in fresh and "outtro" in fresh
    assert db.stale_blocks(fresh, tmp_path) == []
    assert db.replace_blocks(fresh, tmp_path) == fresh  # idempotent
    (tmp_path / "results" / "figures" / "fig04_b.png").write_bytes(b"x")
    assert db.stale_blocks(fresh, tmp_path) == ["figures"]  # a source changed


def test_figure_families_account_for_every_png(tmp_path: Path) -> None:
    """Family rows sum to the total, so a figure with an unusual prefix cannot go uncounted."""
    figdir = tmp_path / "results" / "figures"
    figdir.mkdir(parents=True)
    for name in ("fig03_a.png", "fig25x_b.png", "m9_fig1_c.png", "m9_fig2_d.png"):
        (figdir / name).write_bytes(b"x")
    _, rows = db.gen_figures(tmp_path, {})
    cells = [line.strip("| ").split(" | ") for line in rows.splitlines()[2:]]
    counts = {k.strip(): int(v) for k, v in cells}
    total = counts.pop("total PNG figures")
    assert counts == {"fig03": 1, "fig25x": 1, "m9_fig": 2} and sum(counts.values()) == total == 4


def test_parameters_are_parsed_and_required(tmp_path: Path) -> None:
    text = "<!-- GEN:repo_sizes commit=abc123 other=1 -->\n<!-- /GEN:repo_sizes -->\n"
    assert db.find_blocks(text)[0].params == {"commit": "abc123", "other": "1"}
    with pytest.raises(db.BlockError, match="missing parameter"):
        db.render_block(tmp_path, "repo_sizes", {})


def test_unknown_block_and_missing_source_are_errors(tmp_path: Path) -> None:
    with pytest.raises(db.BlockError, match="unknown generated block"):
        db.render_block(tmp_path, "nope", {})
    with pytest.raises(db.BlockError, match="source missing"):
        db.render_block(tmp_path, "hybrid", {})


def test_md_table_shape() -> None:
    t = db.md_table(["a", "b"], [["1", "2"], ["3", "4"]])
    assert t.splitlines() == ["| a | b |", "|---|---|", "| 1 | 2 |", "| 3 | 4 |"]


# --------------------------------------------------------------------------- paper audit
def test_eq4_finds_exactly_the_violating_row(tmp_path: Path) -> None:
    good = paper_line("unsw-nb15", "knn", 0.95, 0.9630, 0.9556, 0.9593, 0.94)
    bad = paper_line("unsw-nb15", "logistic-regression", 0.96, 0.9384, 0.9966, 0.9966, 0.91)
    (tmp_path / "RESULTS.md").write_text(results_md([good, bad]), "utf-8")
    _, body = db.gen_eq4(tmp_path, {})
    assert "logistic-regression" in body and "0.9666" in body
    assert "| unsw-nb15 | knn |" not in body  # 0.9593 matches Eq. 4
    assert "1 differ from Eq. 4" in body


def test_f4_window_and_prevalence_from_hybrid_counts(tmp_path: Path) -> None:
    (tmp_path / "RESULTS.md").write_text(results_md(), "utf-8")
    _, body = db.gen_f4(tmp_path, {})
    assert "| CSE-CIC-IDS2018 | 15583 | 0.498 |" in body
    assert "51,941-51,943" in body
    assert "57,771-57,773" in body  # NSL-KDD
    nsl = next(line for line in body.splitlines() if line.startswith("| NSL-KDD"))
    assert "-9." in nsl  # about nine and a half binomial sigmas below one half


def test_dl_rows_identical_and_implied_prevalence(tmp_path: Path) -> None:
    rows = []
    for slug in HYBRIDS:
        rows.append(paper_line(slug, "cnn", 0.9822, 0.9825, 0.9821, 0.9822, 0.9951))
        rows.append(paper_line(slug, "ann", 0.9773, 0.9779, 0.9772, 0.9773, 0.9949))
        rows.append(paper_line(slug, "mlp", 0.9798, 0.9803, 0.9798, 0.9798, 0.9942))
    (tmp_path / "RESULTS.md").write_text(results_md(rows), "utf-8")
    _, body = db.gen_dl(tmp_path, {})
    cnn = next(line for line in body.splitlines() if line.startswith("| cnn"))
    assert "| yes |" in cnn and "0.992" in cnn and "0.219" in cnn
    # a changed row in one dataset breaks "identical"
    rows[0] = paper_line("cse-cic-ids2018", "cnn", 0.9, 0.9825, 0.9821, 0.9822, 0.9951)
    (tmp_path / "RESULTS.md").write_text(results_md(rows), "utf-8")
    _, body2 = db.gen_dl(tmp_path, {})
    assert "| no |" in next(line for line in body2.splitlines() if line.startswith("| cnn"))


# -------------------------------------------------------------------------------- tables
def table_row(model: str, metric: str, **kw: object) -> dict[str, object]:
    base: dict[str, object] = {
        "dataset": "nsl_kdd",
        "table": 9,
        "model": model,
        "metric": metric,
        "paper_reported_mean": "",
        "paper_reported_std": "",
        "paper_reported_k": 0,
        "paper_reported_n": 0,
        "paper_reported_status": "n/a",
        "paper_mode_mean": 0.9,
        "paper_mode_std": 0.01,
        "paper_mode_k": 3,
        "paper_mode_n": 3,
        "paper_mode_status": "ok",
        "honest_U_mean": 0.8,
        "honest_U_std": 0.02,
        "honest_U_k": 5,
        "honest_U_n": 5,
        "honest_U_status": "ok",
        "honest_B_mean": 0.85,
        "honest_B_std": 0.02,
        "honest_B_k": 5,
        "honest_B_n": 5,
        "honest_B_status": "ok",
        "markers": "",
    }
    base.update(kw)
    return base


def test_cmp_marks_not_run_partial_and_difference(tmp_path: Path) -> None:
    rows = [
        table_row(
            "knn", "accuracy", paper_reported_mean=0.95, paper_reported_k=1, paper_reported_n=1
        ),
        table_row(
            "knn",
            "f1",
            paper_reported_mean=0.94,
            paper_reported_k=1,
            paper_reported_n=1,
            honest_B_k=2,
        ),
        table_row("svm", "accuracy", paper_mode_mean="", paper_mode_k=0),
        table_row("svm", "f1", paper_mode_mean="", paper_mode_k=0, markers="DEV-07"),
    ]
    write_csv(tmp_path / "results/tables/table_9_nsl-kdd.csv", rows)
    prov = [
        {
            "table": 9,
            "dataset": "nsl_kdd",
            "panel": "paper_reported",
            "model": "*",
            "metric": "prevalence",
            "text": "0.463",
        }
    ]
    write_csv(tmp_path / "results/tables/provenance.csv", prov)
    _, body = db.gen_cmp(tmp_path, {"dataset": "nsl_kdd"})
    knn = next(line for line in body.splitlines() if line.startswith("| knn"))
    assert "94.00" in knn and "90.00±1.00" in knn and "-4.00" in knn
    assert "80.00±2.00" in knn and "85.00±2.00 (2/5)" in knn
    svm = next(line for line in body.splitlines() if line.startswith("| svm"))
    assert "NOT RUN" in svm and "[DEV-07]" in svm and "n/a" in svm
    assert "paper_reported 0.463" in body


def test_incomplete_lists_only_short_cells(tmp_path: Path) -> None:
    for key, no, _slug in db.DATASETS:
        rows = [table_row("knn", "f1"), table_row("svm", "f1", honest_U_k=3, paper_mode_k=0)]
        write_csv(tmp_path / f"results/tables/table_{no}_{db.RESULTS_SLUG[key]}.csv", rows)
    _, body = db.gen_incomplete(tmp_path, {})
    assert body.count("| svm | honest_U | 3 of 5 |") == 4
    assert body.count("| svm | paper_mode | 0 of 3 |") == 4
    assert "| knn |" not in body


def test_decomposition_formats_mean_and_unit_counts(tmp_path: Path) -> None:
    rows = []
    for key, _, _ in db.DATASETS:
        for q, m in (("D_synth", 0.0123), ("D_leak", -0.004), ("D_bal", 0.0), ("D_prev", -0.02)):
            rows.append(
                {
                    "dataset": key,
                    "model": "random_forest",
                    "quantity": q,
                    "metric": "f1",
                    "n_units": 15,
                    "mean": m,
                    "std": 0.001,
                    "n_positive": 7,
                }
            )
    write_csv(tmp_path / "results/analysis/m6b_decomposition.csv", rows)
    _, body = db.gen_decomposition(tmp_path, {"metric": "f1", "models": "random_forest"})
    assert (
        "| CSE-CIC-IDS2018 | random_forest | +0.0123 (7/15) | -0.0040 (7/15) | +0.0000 (7/15) |"
        in body
    )


# --------------------------------------------------------------------- sessions and git
def test_sessions_requires_a_metadata_row_for_every_file(tmp_path: Path) -> None:
    (tmp_path / "sessions").mkdir()
    (tmp_path / "sessions" / "2026-10-01-00-a.md").write_text(
        "# Session 2026-10-01-00 — first task\n", "utf-8"
    )
    write_csv(
        tmp_path / "docs/authorship_sessions.csv",
        [{"session": "2026-10-01-00", "produced": "scaffold", "decided_by": "Claude Code"}],
    )
    _, body = db.gen_sessions(tmp_path, {})
    assert "first task" in body and "scaffold" in body and "../sessions/2026-10-01-00-a.md" in body
    (tmp_path / "sessions" / "2026-10-01-01-b.md").write_text(
        "# Session 2026-10-01-01 — second\n", "utf-8"
    )
    with pytest.raises(db.BlockError, match="no row for session 2026-10-01-01"):
        db.gen_sessions(tmp_path, {})
    write_csv(
        tmp_path / "docs/authorship_sessions.csv",
        [
            {"session": s, "produced": "x", "decided_by": "y"}
            for s in ("2026-10-01-00", "2026-10-01-01", "2026-10-01-99")
        ],
    )
    with pytest.raises(db.BlockError, match="without a session file"):
        db.gen_sessions(tmp_path, {})


@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_git_blocks_use_the_named_commit(tmp_path: Path) -> None:
    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=tmp_path, check=True, capture_output=True, text=True
        ).stdout.strip()

    git("init", "-q")
    git("config", "user.email", "t@example.org")
    git("config", "user.name", "T")
    (tmp_path / "a.txt").write_text("x" * 1500, "utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "b.txt").write_text("y" * 500, "utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "one\n\nCo-Authored-By: Some Model 1 <noreply@example.org>")
    first = git("rev-parse", "HEAD")
    (tmp_path / "later.txt").write_text("z" * 9000, "utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "two")
    _, sizes = db.gen_repo_sizes(tmp_path, {"commit": first})
    assert (
        "all tracked files | 2 | 0.00" in sizes and "later.txt" not in sizes
    )  # later commit excluded
    assert "`a.txt` | 0.00" in sizes
    _, attr = db.gen_git_attribution(tmp_path, {"commit": first})
    assert "| commits up to the commit named | 1 |" in attr
    assert "naming Some Model 1 | 1 |" in attr
    _, attr2 = db.gen_git_attribution(tmp_path, {"commit": "HEAD"})
    assert "| commits up to the commit named | 2 |" in attr2
