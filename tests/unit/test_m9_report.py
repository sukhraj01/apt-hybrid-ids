"""M9 report: provenance checks, the frozen hypothesis rules, CSVs and figures (DEV-38 item 8)."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from m9_fixtures import make_frame, make_spec, spy_build

from apt_ids.bench import crossday as cd
from apt_ids.bench import m9_report as rep
from apt_ids.util.config import ConfigError

GIT = {"commit": "c", "branch": "main", "dirty": False}


@pytest.fixture(scope="module")
def logs(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, cd.CrossDaySpec]:
    out = tmp_path_factory.mktemp("m9logs")
    cf, spec = make_frame(), make_spec()
    for split in spec.splits:
        for seed in spec.seeds:
            res = cd.run_unit(cf, spec, split, seed, build=spy_build)
            cd.write_unit_log(res, out, {"python": "t"}, GIT)
    return out, spec


def test_load_units_verifies_hashes_and_cleanliness(
    logs: tuple[Path, cd.CrossDaySpec], tmp_path: Path
) -> None:
    out, spec = logs
    assert len(rep.load_units(out, spec)) == 9
    with pytest.raises(ConfigError, match="missing unit log"):
        rep.load_units(tmp_path, spec)
    other = replace(spec, threshold_max_fpr=0.02)
    with pytest.raises(ConfigError, match="missing unit log"):  # different design, different hash
        rep.load_units(out, other)
    for f in out.glob("*.json"):  # a dirty-tree log is refused
        data = json.loads(f.read_text("utf-8"))
        data["git"]["dirty"] = True
        (tmp_path / f.name).write_text(json.dumps(data), "utf-8")
    with pytest.raises(ConfigError, match="git.dirty"):
        rep.load_units(tmp_path, spec)


def test_paired_rule_boundaries() -> None:
    lab = tuple(f"u{i}" for i in range(6))

    def mk(*d: float | None) -> rep.Paired:
        return rep.Paired(tuple(d), lab)

    assert mk(0.03, 0.03, 0.03, 0.03, 0.03, 0.03).rule_met()
    assert not mk(0.1, 0.1, 0.1, 0.1, 0.1, -0.5).rule_met()  # five positive, mean below +0.02
    assert mk(0.5, 0.5, 0.5, 0.5, 0.5, -0.1).rule_met()  # five positive, mean above
    assert not mk(0.5, 0.5, 0.5, 0.5, -0.1, -0.1).rule_met()  # only four positive
    assert not mk(0.02, 0.02, 0.02, 0.02, 0.02, 0.0).rule_met()  # a zero difference is not positive
    assert mk(0.02, 0.02, 0.02, 0.02, 0.02, 0.02).rule_met()  # exactly +0.02 passes
    assert not mk(0.5, 0.5, 0.5, 0.5, 0.5, None).rule_met()  # an undefined unit blocks SUPPORTED
    assert mk(0.5, None, 0.5, 0.5, 0.5, 0.5).n_positive == 5


def test_hypothesis_table_has_exactly_the_registered_rows(
    logs: tuple[Path, cd.CrossDaySpec],
) -> None:
    units = rep.load_units(*logs)
    rows = rep.hypothesis_rows(units)
    verdicts = {r["hypothesis"]: r["verdict"] for r in rows if r["role"] == "verdict"}
    assert set(verdicts) == {"H-port", "H-weight", "H-threshold"}
    assert all(v in ("SUPPORTED", "NOT SUPPORTED") for v in verdicts.values())
    assert {r["hypothesis"] for r in rows} == {"H-port", "H-weight", "H-threshold", "H-or"}
    port = next(r for r in rows if r["hypothesis"] == "H-port" and r["metric"] == "tpr_at_fpr_1pct")
    assert port["n_units"] == 6 and len(port["unit_differences"].split("; ")) == 6
    # the spy models give D1 and A1 the same first feature only if it is shared; recompute by hand
    diffs = []
    for split in ("X1", "X2"):
        for seed in (0, 1, 2):
            u = units[(split, seed)]
            diffs.append(u.arm("D1")["tpr_at_fpr"]["0.01"] - u.arm("A1")["tpr_at_fpr"]["0.01"])
    assert float(port["mean_paired_difference"]) == pytest.approx(float(np.mean(diffs)), abs=1e-6)
    assert port["positive_units"] == sum(d > 0 for d in diffs)
    or_row = next(r for r in rows if r["hypothesis"] == "H-or")
    assert or_row["verdict"].startswith("no verdict")


def test_threshold_hypothesis_counts_units_inside_the_band(
    logs: tuple[Path, cd.CrossDaySpec],
) -> None:
    units = rep.load_units(*logs)
    row = next(r for r in rep.hypothesis_rows(units) if r["hypothesis"] == "H-threshold")
    inside = 0
    for split in ("X1", "X2"):
        for seed in (0, 1, 2):
            fpr = units[(split, seed)].arm("R2")["metrics"]["fpr"]
            inside += int(0.005 <= fpr <= 0.02)
    assert row["positive_units"] == inside
    assert row["verdict"] == ("SUPPORTED" if inside >= 5 else "NOT SUPPORTED")


def test_csvs_and_figures_are_written(logs: tuple[Path, cd.CrossDaySpec], tmp_path: Path) -> None:
    units = rep.load_units(*logs)
    frame_counts: dict[str, Any] = {
        "frame": {"per_day": {"Monday": 5}, "per_family": {"Benign": 5},
                  "per_day_family": {"Monday|Benign": 5}}
    }  # fmt: skip
    out = rep.build_all(units, tmp_path / "a", tmp_path / "f", frame_counts)
    for name in (
        "m9_unit_metrics.csv", "m9_family_recall.csv", "m9_split_counts.csv", "m9_hypotheses.csv",
        "m9_gap.csv", "m9_threshold_transfer.csv", "m9_frame_counts.csv",
    ):  # fmt: skip
        assert out[name].is_file() and out[name].stat().st_size > 0
    for fig in (
        "m9_fig1_tpr_at_1pct_fpr_by_arm", "m9_fig2_family_recall_a1",
        "m9_fig3_r2_realised_fpr", "m9_fig4_roc_a1",
    ):  # fmt: skip
        assert (tmp_path / "f" / f"{fig}.png").stat().st_size > 1000
        side = json.loads((tmp_path / "f" / f"{fig}.json").read_text("utf-8"))
        assert len(side["sources"]) == 9 and all(len(s["sha256"]) == 64 for s in side["sources"])
    metrics = (tmp_path / "a" / "m9_unit_metrics.csv").read_text("utf-8").splitlines()
    assert len(metrics) == 1 + 9 * 7  # header + 9 units x (6 arms + 1 reference)
    gap = (tmp_path / "a" / "m9_gap.csv").read_text("utf-8")
    assert "gap_to_X0" in gap and "tpr_0.01" in gap


def test_results_lines_cover_every_arm_split_and_hypothesis(
    logs: tuple[Path, cd.CrossDaySpec],
) -> None:
    units = rep.load_units(*logs)
    lines = rep.results_lines(units, "2026-10-08")
    assert len(lines) == 3 * 7 + 4  # 7 arms x 3 splits, H-port, H-weight, H-threshold, H-or
    assert all(line.count(" | ") == 6 and " | measured | " in line for line in lines)
    assert any("M9 X1 A0" in line and "F1/DEV-28" in line for line in lines)
    assert any("M9 H-port" in line and "verdict=" in line for line in lines)


def test_docs_generators_render_from_the_committed_csvs() -> None:
    from apt_ids.bench.docs_blocks import render_block

    root = Path(__file__).resolve().parents[2]
    for name in ("m9_gap", "m9_hypotheses", "m9_threshold", "m9_families"):
        body = render_block(root, name, {})
        assert "|" in body and "Generated by" in body
    hyp = render_block(root, "m9_hypotheses", {})
    assert hyp.count("SUPPORTED") >= 3
