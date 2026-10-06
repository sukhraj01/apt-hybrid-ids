"""bench.analysis (M6b, DEV-33): decomposition arithmetic, ablation differences, cross-check."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import pytest
from bench_fixtures import FAST, config, make_dataset
from test_bench_ablation import make_spec

from apt_ids.bench import analysis, harness
from apt_ids.bench.ablation import REPORTED_METRICS, run_unit, unit_log_payload
from apt_ids.bench.analysis import Selector


def _metrics(f1: float | None, roc: float | None = 0.9) -> dict[str, float | None]:
    m: dict[str, float | None] = dict.fromkeys(REPORTED_METRICS, 0.5)
    m["f1"], m["roc_auc"] = f1, roc
    return m


def _log(
    dataset: str, variant: str, seed: int, cells: dict[tuple[str, str], list[float | None]]
) -> dict[str, Any]:
    """A minimal M6b log: model ``m``, one fold per list entry, f1 = the listed value."""
    n_folds = len(next(iter(cells.values())))
    folds = []
    for k in range(n_folds):
        by_arm: dict[str, dict[str, Any]] = {}
        for (arm, view), vals in cells.items():
            rec = by_arm.setdefault(arm, {"arm": arm, "features": None, "models": []})
            if not rec["models"]:
                rec["models"].append({"model": "m", "views": {}})
            rec["models"][0]["views"][view] = _metrics(vals[k])
        folds.append({"fold": k, "arms": list(by_arm.values())})
    return {"dataset": dataset, "variant": variant, "seed": seed, "folds": folds}


def test_decomposition_arithmetic_on_a_hand_computed_case() -> None:
    # two units (folds 0, 1) of one seed; F1 of every (arm, view) cell
    cells = {
        ("L", "all"): [0.99, 0.97],
        ("L", "real"): [0.95, 0.93],
        ("H1", "natural"): [0.90, 0.94],
        ("H0", "natural"): [0.91, 0.90],
        ("H0", "P"): [0.97, 0.95],
    }
    index = analysis.build_index([_log("d", "main", 0, cells)])
    rows = {(r.quantity, r.metric): r for r in analysis.decomposition(index, "d")}
    synth = rows[("D_synth", "f1")]  # (.99-.95, .97-.93) = (.04, .04)
    assert synth.n == 2 and synth.n_positive == 2
    assert synth.summary.mean == pytest.approx(0.04) and synth.summary.std == pytest.approx(0.0)
    leak = rows[("D_leak", "f1")]  # (.95-.90, .93-.94) = (.05, -.01)
    assert leak.summary.mean == pytest.approx(0.02) and leak.n_positive == 1
    assert leak.summary.std == pytest.approx(math.sqrt(((0.03) ** 2 + (0.03) ** 2) / 1))
    bal = rows[("D_bal", "f1")]  # (.90-.91, .94-.90) = (-.01, .04)
    assert bal.summary.mean == pytest.approx(0.015) and bal.n_positive == 1
    prev = rows[("D_prev", "f1")]  # (.91-.97, .90-.95) = (-.06, -.05)
    assert prev.summary.mean == pytest.approx(-0.055) and prev.n_positive == 0
    # roc_auc is 0.9 in every cell: every difference is exactly 0, none strictly positive
    assert rows[("D_leak", "roc_auc")].summary.mean == pytest.approx(0.0)
    assert rows[("D_leak", "roc_auc")].n_positive == 0


def test_undefined_values_drop_their_unit_and_the_count_says_so() -> None:
    cells = {("H1", "natural"): [0.9, None, 0.8], ("H0", "natural"): [0.8, 0.7, 0.9]}
    index = analysis.build_index([_log("d", "main", 0, cells)])
    pairs = analysis.paired_values(
        index,
        Selector("d", "main", "m", "H1", "natural"),
        Selector("d", "main", "m", "H0", "natural"),
        "f1",
    )
    assert sorted(pairs) == [(0, 0), (0, 2)]  # the unit with an undefined value is skipped
    row = next(
        r for r in analysis.decomposition(index, "d") if r.quantity == "D_bal" and r.metric == "f1"
    )
    assert row.n == 2 and row.n_positive == 1  # (.9-.8, .8-.9)


def test_units_pool_over_fold_seeds_and_pair_only_matching_units() -> None:
    a = _log("d", "main", 0, {("H1", "natural"): [0.9], ("H0", "natural"): [0.8]})
    b = _log("d", "main", 1, {("H1", "natural"): [0.7], ("H0", "natural"): [0.6]})
    index = analysis.build_index([a, b])
    row = next(
        r for r in analysis.decomposition(index, "d") if r.quantity == "D_bal" and r.metric == "f1"
    )
    assert row.n == 2 and row.summary.mean == pytest.approx(0.1) and row.n_positive == 2


def test_ablation_diffs_are_with_minus_without() -> None:
    cells = {("H0", "natural"): [0.9, 0.8], ("L", "real"): [0.7, 0.6]}
    with_port = _log("d", "main", 0, cells)
    without = _log("d", "ablation", 0, {("H0", "natural"): [0.5, 0.6], ("L", "real"): [0.7, 0.5]})
    index = analysis.build_index([with_port, without])
    rows = {(r.quantity, r.metric): r for r in analysis.ablation_diffs(index, "d")}
    h0 = rows[("with-without H0/natural", "f1")]
    assert h0.summary.mean == pytest.approx(0.3) and h0.n_positive == 2
    leak = rows[("with-without L/real", "f1")]
    assert leak.summary.mean == pytest.approx(0.05) and leak.n_positive == 1


def test_mi_means_rank_by_mean_score_and_count_the_fits() -> None:
    def fit(ranking: list[list[Any]]) -> dict[str, Any]:
        return {"arm": "H0", "features": {"mi_ranking": ranking}, "models": []}

    log = {
        "dataset": "d",
        "variant": "main",
        "seed": 0,
        "folds": [
            {"fold": 0, "arms": [fit([["a", 0.5], ["b", 0.3]])]},
            {"fold": 1, "arms": [fit([["b", 0.5], ["c", 0.1]])]},
        ],
    }
    top = analysis.mi_means([log], "d", "main", "H0", top=2)
    assert [(f, round(s, 3), k, n) for f, s, k, n in top] == [("a", 0.5, 1, 2), ("b", 0.4, 2, 2)]


def test_mi_top_single_reads_one_fit() -> None:
    def fit(ranking: list[list[Any]]) -> dict[str, Any]:
        return {"arm": "H0", "features": {"mi_ranking": ranking}, "models": []}

    logs = [
        {
            "dataset": "d",
            "variant": "main",
            "seed": s,
            "folds": [{"fold": 0, "arms": [fit([[f"f{s}", 0.9], ["g", 0.1]])]}],
        }
        for s in (0, 1)
    ]
    assert analysis.mi_top_single(logs, "d", "main", "H0", top=1) == [("f0", 0.9)]
    assert analysis.mi_top_single(logs, "d", "main", "H0", seed=1, top=2) == [
        ("f1", 0.9),
        ("g", 0.1),
    ]
    assert analysis.mi_top_single(logs, "d", "ablation", "H0") == []


def test_prevalence_sanity_reports_the_largest_difference() -> None:
    a = _log("d", "main", 0, {("H0", "natural"): [0.9], ("H0", "P"): [0.8]})
    index = analysis.build_index([a])
    rows = analysis.prevalence_sanity(index, "d")
    roc = next(r for r in rows if r.pair == "H0/natural vs P" and r.metric == "roc_auc")
    assert roc.max_abs_diff == pytest.approx(0.0) and roc.n_pairs == 1  # fake roc is constant


def test_crosscheck_matches_when_the_same_frame_is_rerun() -> None:
    from apt_ids.bench.runlog import run_log_payload

    ds, cfg = make_dataset(), config(models=FAST)
    spec = make_spec(FAST)
    mine = unit_log_payload(
        run_unit(ds, cfg, spec, "synthetic", "main", 0), {}, {"commit": "c", "dirty": False}
    )
    m5 = [
        run_log_payload(harness.run_honest_mode(ds, cfg, 0, arm), {}, {"dirty": False})  # type: ignore[arg-type]
        for arm in ("U", "B")
    ]
    rows = analysis.crosscheck([mine], m5, "synthetic")
    assert {r.pair for r in rows} == {"H0 vs arm U", "H1 vs arm B"}
    assert len(rows) == 2 * len(FAST)
    assert max(r.max_abs_diff for r in rows) < 1e-9 and not any(r.count_mismatch for r in rows)


def test_hybrid_comparison_counts_and_recall_above_precision() -> None:
    def log(f1: float, p: float, r: float, model: str) -> dict[str, Any]:
        return {
            "folds": [
                {
                    "models": [
                        {"model": model, "metrics": {"f1": f1, "precision": p, "recall": r}},
                    ]
                }
            ]
        }

    both = lambda c, s: [  # noqa: E731
        {"folds": log(*c, "hybrid_combo")["folds"] + log(*s, "hybrid_proba_avg")["folds"]}
    ]
    paper = {"hybrid-rf-xgb": {"f1": 0.98, "prec": 0.97, "rec": 0.99}}
    logs = {
        "x": both((0.97, 0.95, 0.99), (0.90, 0.95, 0.85)),  # combo closer (gap .01 vs .08)
        "y": both((0.90, 0.95, 0.85), (0.975, 0.97, 0.98)),  # proba closer
    }
    # fold lists are merged per log, so metric_summary sees both models in one fold
    rows = analysis.hybrid_comparison(logs, {"x": paper, "y": paper})
    assert [r.closer for r in rows] == ["hybrid_combo", "hybrid_proba_avg"]
    assert analysis.hybrid_counts(rows) == {"hybrid_combo": 1, "hybrid_proba_avg": 1, "tie": 0}
    flags = analysis.hybrid_recall_above_precision(rows[0])
    assert flags == {"paper": True, "hybrid_combo": True, "hybrid_proba_avg": False}
    assert rows[0].combo_gap == pytest.approx(0.01)


def test_write_csv_formats_floats_and_none(tmp_path: Path) -> None:
    path = tmp_path / "sub" / "t.csv"
    analysis.write_csv(path, ["a", "b", "c"], [[1, 0.123456789, None], ["x", 2.0, 3]])
    assert path.read_text("utf-8") == "a,b,c\n1,0.123457,\nx,2.000000,3\n"
