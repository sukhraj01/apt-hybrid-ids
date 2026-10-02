"""The pre-registered H-ST script, exercised on synthetic data only (no real counts)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "docs" / "evidence" / "data_hst_smotetomek.py"


@pytest.fixture(scope="module")
def h() -> ModuleType:
    spec = importlib.util.spec_from_file_location("data_hst_smotetomek", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["data_hst_smotetomek"] = mod
    spec.loader.exec_module(mod)
    return mod


def _s0(n_benign: int = 400, n_attack: int = 60, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n = n_benign + n_attack
    x = np.vstack([rng.normal(0, 1, (n_benign, 3)), rng.normal(1, 1, (n_attack, 3))])
    frame = pd.DataFrame(x, columns=["f1", "f2", "f3"])
    frame["Protocol"] = rng.choice([0.0, 6.0, 17.0], n)
    frame["label"] = [0] * n_benign + [1] * n_attack
    frame["attack_category"] = ["Benign"] * n_benign + ["DoS"] * n_attack
    frame["attack_type"] = frame["attack_category"]
    frame["source_file"] = pd.Categorical(rng.choice(["a", "b"], n))
    return frame


def test_preregistered_constants_match_the_prompt(h: ModuleType) -> None:
    assert h.SEEDS == (0, 1, 2, 3, 4)
    assert h.FS_NAMES == ("FS_unscaled", "FS_scaled")
    assert h.SPECS["nsl_kdd"].window == (57_771, 57_773)
    assert h.SPECS["cic_ids2017"].window == (89_051, 89_053)
    assert h.SPECS["cse_cic_ids2018"].window == (51_941, 51_943)
    assert [h.SPECS[k].frac for k in ("nsl_kdd", "cic_ids2017", "cse_cic_ids2018")] == [
        0.4,
        0.02,
        0.002,
    ]
    assert [h.SPECS[k].target_prevalence for k in h.SPECS] == [0.463, 0.502, 0.498]
    assert h.SPECS["nsl_kdd"].variants == ("V1", "V2")
    assert len(h.SPECS["cic_ids2017"].variants) == 2
    assert len(h.SPECS["cse_cic_ids2018"].variants) == 1


@pytest.mark.parametrize(
    ("lo_hi", "rng", "expected"),
    [
        ((100, 102), (90, 100), "SUPPORTED"),  # touches the lower edge
        ((100, 102), (102, 110), "SUPPORTED"),  # touches the upper edge
        ((100, 102), (50, 200), "SUPPORTED"),  # contains the window
        ((1000, 1002), (989, 999), "NEAR"),  # gap 3 <= 1% of 1000
        ((1000, 1002), (1012, 1020), "NEAR"),  # gap 10 <= 1% of 1002
        ((1000, 1002), (1013, 1020), "REFUTED"),  # gap 11 > 10.02
        ((1000, 1002), (900, 950), "REFUTED"),
    ],
)
def test_status_rule(
    h: ModuleType, lo_hi: tuple[int, int], rng: tuple[int, int], expected: str
) -> None:
    assert h.status(rng[0], rng[1], lo_hi) == expected


def test_feature_space_unscaled_vs_scaled(h: ModuleType) -> None:
    s0 = _s0()
    feats = ["f1", "f2", "f3", "Protocol"]
    un = h.feature_space(s0, feats, ["Protocol"], "FS_unscaled")
    sc = h.feature_space(s0, feats, ["Protocol"], "FS_scaled")
    assert "Protocol" not in un.columns and "Protocol_6" in un.columns
    assert list(un.columns) == list(sc.columns)
    assert abs(float(un["f1"].mean())) > 1e-9 or abs(float(un["f1"].std(ddof=0)) - 1) > 1e-9
    assert np.allclose(sc.mean(), 0.0, atol=1e-9)
    with pytest.raises(ValueError):
        h.feature_space(s0, feats, ["Protocol"], "FS_other")


def test_run_one_arithmetic_and_balance(h: ModuleType) -> None:
    s0 = _s0()
    feats = ["f1", "f2", "f3", "Protocol"]
    r = h.run_one(s0, feats, "label", ["Protocol"], "FS_unscaled", 1)
    assert r["B"] == 400 and r["attack_before"] == 60
    assert r["synthetic"] == 340
    assert r["n_benign_final"] == r["n_attack_final"]
    assert r["lost_benign"] == r["lost_attack"] == r["L"]
    assert r["n_final"] == r["formula_2B_minus_2L"] == 2 * 400 - 2 * r["L"]
    assert r["share"] == 0.5
    assert abs(r["test_prevalence"] - 0.5) < 0.01
    assert r["n_test"] == int(np.ceil(0.3 * r["n_final"]))


def test_run_one_reproducible_per_seed(h: ModuleType) -> None:
    s0 = _s0()
    feats = ["f1", "f2", "f3", "Protocol"]
    a = h.run_one(s0, feats, "label", ["Protocol"], "FS_scaled", 2)
    b = h.run_one(s0, feats, "label", ["Protocol"], "FS_scaled", 2)
    assert a == b


def test_cleaned_orders_two_orders_and_reports(h: ModuleType) -> None:
    s0 = _s0()
    dup = s0.iloc[:30].copy()  # exact duplicates in other source_file rows
    dup["source_file"] = pd.Categorical(
        ["b"] * len(dup), categories=s0["source_file"].cat.categories
    )
    s0 = pd.concat([s0, dup], ignore_index=True)
    s0.loc[5, "f1"] = np.inf
    feats = ["f1", "f2", "f3", "Protocol"]
    orders, rep = h.cleaned_orders(s0, feats, "label", "attack_category", 0.5, ("A", "B"))
    assert set(orders) == {"A", "B"} and set(orders["A"]) == set(h.SEEDS)
    assert rep["A"]["clean_s0"]["dropped_nonfinite"] == 1
    assert (
        rep["A"]["clean_s0"]["dropped_duplicates"] == 29
    )  # row 5 is inf, so its copy is not a duplicate
    for seed in h.SEEDS:
        for variant in ("A", "B"):
            frame = orders[variant][seed]
            assert np.isfinite(frame[feats].to_numpy()).all()
            assert not frame.duplicated(subset=[*feats, "label"]).any()
    assert rep["B"]["per_seed"][0]["rows_in"] == rep["B"]["per_seed"][0]["sampled_n"]


def test_run_variant_summary_and_status(h: ModuleType) -> None:
    s0 = _s0()
    feats = ["f1", "f2", "f3", "Protocol"]
    spec = h.Spec("x", 0.5, (1, 2), 0.5, ("Protocol",), ("v",))
    cleaned = {seed: s0 for seed in h.SEEDS}
    cells = h.run_variant(cleaned, feats, "label", spec, fs_names=("FS_unscaled",))
    cell = cells["FS_unscaled"]
    assert cell["status"] == "REFUTED"
    assert len(cell["runs"]) == 5
    assert cell["n_final_min"] <= cell["n_final_max"]
    assert cell["L_min"] is not None and cell["L_min"] <= cell["L_max"]
