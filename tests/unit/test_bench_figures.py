"""Figures from logs: every figure builds, is labelled, traceable and deterministic (DEV-34)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from m7a_fixtures import build_logs, paper_results_md

from apt_ids.bench import figures
from apt_ids.bench.figures import LABEL, build_figures, catalogue, verify_sidecars


@pytest.fixture(scope="module")
def world(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path, Path]:
    root = tmp_path_factory.mktemp("figs")
    logs = root / "logs"
    build_logs(logs, curves=True)
    md = root / "RESULTS.md"
    md.write_text(paper_results_md(), "utf-8")
    out = root / "figures"
    build_figures(logs, md, out)
    return logs, md, out


def test_catalogue_is_the_a_and_b_figures_and_no_shap() -> None:
    labels = [s.paper_figure for s in catalogue()]
    assert labels == [
        "Fig. 3", "Fig. 4", "Fig. 5", "Fig. 6", "Fig. 7", "Fig. 8", "Fig. 9", "Fig. 8x",
        "Fig. 9x", "Fig. 11", "Fig. 12", "Fig. 13", "Fig. 14", "Fig. 16", "Fig. 17", "Fig. 18",
        "Fig. 19", "Fig. 20", "Fig. 21", "Fig. 22", "Fig. 23", "Fig. 24", "Fig. 27",
    ]  # fmt: skip
    assert {s.klass for s in catalogue() if s.paper_figure in ("Fig. 12", "Fig. 24")} == {"b"}
    assert "Fig. 25" not in labels and "Fig. 26" not in labels


def test_every_figure_has_png_svg_and_a_labelled_sidecar(world: tuple[Path, Path, Path]) -> None:
    logs, _md, out = world
    names = sorted(p.stem for p in out.glob("*.json"))
    assert len(names) == len(catalogue())
    for n in names:
        assert (out / f"{n}.png").stat().st_size > 2000 and (out / f"{n}.svg").stat().st_size > 2000
        meta = json.loads((out / f"{n}.json").read_text())
        assert meta["label"] == LABEL == "measured (this reproduction)"
        assert meta["modes"] and meta["seeds"] and meta["sources"]
    assert verify_sidecars(out, logs) == len(names)


def test_roc_sidecar_holds_curve_values_and_stored_aucs(world: tuple[Path, Path, Path]) -> None:
    _logs, _md, out = world
    meta = json.loads((out / "fig24_roc_pr_unsw_nb15_hybrid_combo.json").read_text())
    for mode in ("paper_mode", "honest_U"):
        d = meta["data"][mode]
        assert len(d["roc_tpr"]) == d["n_points"] == 20
        assert all(b >= a for a, b in zip(d["roc_tpr"], d["roc_tpr"][1:], strict=False))
        assert 0 <= d["roc_auc"] <= 1 and 0 <= d["paper_auc"] <= 1
        assert len(d["hard_label_fpr_tpr"]) == 2
    assert all(s["run_id"].startswith("curves_") for s in meta["sources"])


def test_a_changed_source_log_is_detected_by_the_sidecar_check(
    world: tuple[Path, Path, Path], tmp_path: Path
) -> None:
    logs, _md, out = world
    work = tmp_path / "logs"
    shutil.copytree(logs, work)
    victim = sorted(work.glob("run_nsl_kdd_paper_paper_seed0*"))[0]
    victim.write_text(victim.read_text().replace('"fit_seconds"', '"fit_seconds" ', 1))
    with pytest.raises(ValueError, match="missing or changed"):
        verify_sidecars(out, work)


def test_building_twice_gives_identical_files(
    world: tuple[Path, Path, Path], tmp_path: Path
) -> None:
    logs, md, out = world
    again = tmp_path / "again"
    build_figures(logs, md, again, only=["Fig. 3", "Fig. 17", "Fig. 22", "Fig. 21"])
    for p in again.iterdir():
        assert p.read_bytes() == (out / p.name).read_bytes(), p.name


def test_mi_figure_falls_back_to_the_seed_zero_curve_log_when_the_run_log_has_no_ranking(
    world: tuple[Path, Path, Path], tmp_path: Path
) -> None:
    logs, md, _out = world
    work = tmp_path / "logs"
    shutil.copytree(logs, work)
    for p in work.glob("run_nsl_kdd_paper_*"):  # as the M5 NSL-KDD logs, made before DEV-31
        d = json.loads(p.read_text())
        del d["folds"][0]["features"]["mi_ranking"]
        p.write_text(json.dumps(d))
    out = tmp_path / "f"
    build_figures(work, md, out, only=["Fig. 8x"])
    meta = json.loads((out / "fig08x_mi_nsl_kdd.json").read_text())
    assert meta["seeds"].startswith("seeds 0 ") and len(meta["sources"]) == 1
    assert meta["sources"][0]["run_id"].startswith("curves_nsl_kdd_paper")


def test_figure_module_names_the_palette_slots() -> None:
    assert (figures.BLUE, figures.ORANGE, figures.AQUA) == ("#2a78d6", "#eb6834", "#1baf7a")
