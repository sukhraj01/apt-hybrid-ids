"""The pre-registered D0-D3 script, exercised on synthetic data only (no real counts)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest
from test_cic_ids2017 import _row, _write

from apt_ids.data import cic_ids2017 as c
from apt_ids.data.sampling import round_count, stratified_sample

SCRIPT = Path(__file__).resolve().parents[2] / "docs" / "evidence" / "data_cic_ids2017.py"


@pytest.fixture(scope="module")
def d() -> ModuleType:
    spec = importlib.util.spec_from_file_location("data_cic_ids2017", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["data_cic_ids2017"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_preregistered_constants_are_consistent(d: ModuleType) -> None:
    d.check_recalled_sums()
    assert sum(d.T_C.values()) == d.T_TOTAL == 56_614
    assert set(d.T_C) <= set(c.CATEGORIES) and set(d.RECALLED_GLOBAL) == set(c.CATEGORIES)
    assert d.TARGET_N == (89_051, 89_053)
    assert float(d.TARGET_SHARE) == pytest.approx(0.50221, abs=1e-5)


def test_rule_counts_match_stratified_sample(d: ModuleType) -> None:
    cells = {"a": {"Benign": 1_000, "Bot": 249, "DDoS": 24}, "b": {"Benign": 777, "DDoS": 600}}
    import pandas as pd

    rows = [(f, cat) for f, per in cells.items() for cat, n in per.items() for _ in range(n)]
    frame = pd.DataFrame(rows, columns=["source_file", "attack_category"])
    for scope, within in (("global", None), ("per-file", "source_file")):
        for rounding in d.ROUNDINGS:
            got = d.rule_counts(cells, scope, rounding, 0.02)
            res = stratified_sample(
                frame, "attack_category", 0.02, 0, within=within, rounding=rounding
            )
            by_class = res.frame["attack_category"].value_counts().to_dict()
            assert got == by_class
    assert d.rule_counts(cells, "global", "half_up", 0.02)["Bot"] == round_count(0.02, 249)
    assert "Bot" not in d.rule_counts({"a": {"Bot": 24}}, "global", "half_up", 0.02)  # rounds to 0


def test_d1_scopes_differ_only_in_benign_and_prediction_logic(d: ModuleType) -> None:
    cells = {
        "f1": {"Benign": 900, "DDoS": 150},  # 18 + 3
        "f2": {"Benign": 900, "DDoS": 100},  # 18 + 2
        "f3": {"Benign": 75},  # 1.5 -> 2 (half-up and half-even: 2 is even)
    }
    # per-file Benign 18 + 18 + 2 = 38; global 0.02 * 1875 = 37.5 -> 38 (half-up) / 38 (half-even)
    r = d.d1(cells, table={"Benign": 38, "DDoS": 5})
    assert r["rules"]["per-file/half_up"]["counts"] == {"Benign": 38, "DDoS": 5}
    assert r["rules"]["per-file/half_even"]["counts"] == {"Benign": 38, "DDoS": 5}
    assert r["exact_rules"]
    r = d.d1(cells, table={"Benign": 39, "DDoS": 5})
    assert r["exact_rules"] == [] and r["prediction_for_this_table4_benign"] == "all NOT-EXACT"
    assert r["rules"]["global/half_up"]["diff"] == {"Benign": -1}


def test_d1_exact_requires_absent_classes_to_be_zero(d: ModuleType) -> None:
    cells = {
        "f": {"Benign": 1000, "Heartbleed": 40}
    }  # 0.02 * 40 = 0.8 -> 1, but T has no Heartbleed
    r = d.d1(cells, table={"Benign": 20})
    assert r["exact_rules"] == [] and r["rules"]["global/half_up"]["diff"] == {"Heartbleed": 1}
    cells = {"f": {"Benign": 1000, "Heartbleed": 11}}  # rounds to 0 -> dropped -> matches
    assert d.d1(cells, table={"Benign": 20})["exact_rules"] == [
        "global/half_up", "global/half_even", "per-file/half_up", "per-file/half_even",
    ]  # fmt: skip


def test_d2_lists_intervals_and_uniqueness(d: ModuleType) -> None:
    cells = {"f": {"Benign": 50_000, "Bot": 1_000}}
    table = {
        "Benign": 1000,
        "Bot": 20,
    }  # exactly f = 0.02 (and the nearby f giving the same counts)
    r = d.d2(cells, table)
    iv = r["combinations"]["global/half_up"]["f_intervals"]
    assert any(lo <= 0.02 <= hi for lo, hi in iv)
    assert r["scope_0.02_is_the_only_exact_f"]["global"] is False or iv == [[0.02, 0.02]]
    assert d.intervals([100, 101, 102, 200]) == [[0.01, 0.0102], [0.02, 0.02]]
    r = d.d2(cells, {"Benign": 3, "Bot": 3})
    assert r["combinations"]["global/half_up"]["f_intervals"] == []


def test_row_digest_normalises_negative_zero_and_includes_label(d: ModuleType) -> None:
    f = np.array([[0.0, 1.0], [-0.0, 1.0], [0.0, 1.0]])
    h = d.row_digests(f, np.array([0, 0, 1]))
    assert h[0] == h[1] and h[0] != h[2] and len(h[0]) == 16


def _frames(tmp_path: Path) -> list[tuple[str, object]]:
    rows = {
        "a": [_row("BENIGN", "1"), _row("BENIGN", "1"), _row("BENIGN", "2"), _row("Bot", "3")],
        "b": [
            _row("BENIGN", "2"),
            _row("BENIGN", "Infinity"),
            _row("BENIGN", "4", "NaN"),
            _row("Bot", "5"),
        ],
    }
    out = []
    for name, lines in rows.items():
        p = tmp_path / f"{name}.csv"
        _write(p, lines)
        out.append((name, c.read_file(p)))
    return out


def test_scan_counts_nan_inf_and_duplicates(tmp_path: Path, d: ModuleType) -> None:
    frames = _frames(tmp_path)
    feats = list(c.read_header(tmp_path / "a.csv").names[: c.N_FEATURES])
    scan = d.scan_files(iter(frames), feats)
    assert scan.rows == {"a": 4, "b": 4}
    assert scan.by_cat["a"] == {"Benign": 3, "Bot": 1} and scan.by_cat["b"] == {
        "Benign": 3,
        "Bot": 1,
    }
    assert scan.nan_inf_rows == {"a": 0, "b": 2}
    assert scan.nan_inf_cols["b"]["Feature 0"] == 1 and scan.nan_inf_cols["b"]["Feature 1"] == 1
    # clean rows: a: (1,2) twice, (2,2), (3,2); b: (2,2) [dup of a's 3rd row], (5,2)
    assert (scan.gid >= 0).sum() == 6
    keep = d._keep_first(scan.gid)
    assert int(keep.sum()) == 4  # {(1,2), (2,2), Bot (3,2), Bot (5,2)}


def test_d0_compares_with_recalled_counts(tmp_path: Path, d: ModuleType) -> None:
    frames = []
    for stem in d.STEMS:
        p = tmp_path / f"{stem}.csv"
        _write(p, [_row("BENIGN", "1"), _row("BENIGN", "Infinity")])
        frames.append((stem, c.read_file(p)))
    feats = list(c.read_header(tmp_path / f"{d.STEMS[0]}.csv").names[: c.N_FEATURES])
    r = d.d0(d.scan_files(iter(frames), feats))
    assert r["nan_inf_rows_total"] == 8 and r["global_by_category"] == {"Benign": 16}
    assert r["cells_total"] == len(r["cells"]) and r["cells_equal"] == 0
    assert all(x["equal"] is (x["recalled"] == x["measured"]) for x in r["cells"])


def test_d3_runs_and_reports_gaps(
    tmp_path: Path, d: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    frames = _frames(tmp_path)
    feats = list(c.read_header(tmp_path / "a.csv").names[: c.N_FEATURES])
    scan = d.scan_files(iter(frames), feats)
    monkeypatch.setattr(d, "F_FIXED", 0.5)
    monkeypatch.setattr(d, "SEEDS", [0, 1, 2])
    r = d.d3(scan, [])
    assert r["rows_dropped_nan_inf"] == 2 and r["duplicates_removed_after_nan_inf_drop"] == 2
    p = r["pipelines"][0]
    assert p["rules"] == ["per-file/half_up"]
    a, b = p["a_clean_then_sample"], p["b_sample_then_clean"]
    assert a["n"] == sum(a["counts"].values()) and a["two_x_benign"] == 2 * a["benign"]
    assert len(b["n_per_seed"]) == 3 and a["gap_n"] > 0
    # both exact rules with equal counts are run once and listed together
    r2 = d.d3(scan, ["global/half_up", "global/half_even"])
    assert len(r2["pipelines"]) == 1 and r2["pipelines"][0]["rules"] == [
        "global/half_up",
        "global/half_even",
    ]
