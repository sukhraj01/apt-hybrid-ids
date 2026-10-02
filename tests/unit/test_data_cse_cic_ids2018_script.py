"""The pre-registered D0-D3 script, exercised on synthetic data only (no real counts)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
import pytest
from test_cic_ids2018 import _fixture, _row

from apt_ids.data import cic_ids2018 as c
from apt_ids.data.sampling import round_count, stratified_sample

SCRIPT = Path(__file__).resolve().parents[2] / "docs" / "evidence" / "data_cse_cic_ids2018.py"


@pytest.fixture(scope="module")
def d() -> ModuleType:
    spec = importlib.util.spec_from_file_location("data_cse_cic_ids2018", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["data_cse_cic_ids2018"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_preregistered_constants_are_consistent(d: ModuleType) -> None:
    d.check_constants()
    assert sum(d.T_C.values()) == d.T_TOTAL == 32_464 and len(d.T_C) == 13
    assert set(d.T_C) <= set(c.CATEGORIES) and len(c.CATEGORIES) == 15
    assert set(c.CATEGORIES) - set(d.T_C) == {"Brute Force-XSS", "SQL Injection"}
    assert sum(d.TABLE2_RECORDS.values()) == d.TABLE2_SUM == 16_233_002
    assert d.TEXT_TOTAL == 16_228_322 and list(d.TABLE2) == list(c.STEMS)
    assert {s: x["Label"] for s, x in d.TABLE2.items() if "Label" in x} == {
        c.STEMS[2]: 1, c.STEMS[7]: 33, c.STEMS[8]: 25,
    }  # fmt: skip
    assert d.TARGET_N == (51_941, 51_943)
    assert float(d.TARGET_SHARE) == pytest.approx(0.49791, abs=1e-5)
    assert d.SEEDS == list(range(20)) and d.F_FIXED == 0.002
    assert (d.GRID_LO, d.GRID_HI, d.GRID_DEN) == (100, 400, 100_000)


def test_table2_cells_reproduce_table3_by_arithmetic_under_every_rule(d: ModuleType) -> None:
    # F3a: the paper's own Table 2 cells give Table 3 (this is arithmetic on the paper, not data).
    ref = d.d1_ref()
    assert ref["outcome"] == "both" and len(ref["exact_rules"]) == 4 and ref["ties"] == []


def test_rule_counts_match_stratified_sample(d: ModuleType) -> None:
    cells = {"a": {"Benign": 10_000, "Bot": 2_490, "DDoS": 240}, "b": {"Benign": 777, "DDoS": 600}}
    rows = [(f, cat) for f, per in cells.items() for cat, n in per.items() for _ in range(n)]
    frame = pd.DataFrame(rows, columns=["source_file", "attack_category"])
    for scope, within in (("global", None), ("per-file", "source_file")):
        for rounding in d.ROUNDINGS:
            got = d.rule_counts(cells, scope, rounding, 0.002)
            res = stratified_sample(
                frame, "attack_category", 0.002, 0, within=within, rounding=rounding
            )
            assert got == res.frame["attack_category"].value_counts().to_dict()
    assert "DDoS" not in d.rule_counts({"a": {"DDoS": 240}}, "global", "half_up", 0.002)  # 0.48


def test_d1_outcomes_global_only_per_file_only_both_neither(d: ModuleType) -> None:
    # Benign in two files: 0.002 * 750 = 1.5 -> 2 and 0.002 * 1000 = 2 -> total 4 per-file;
    # globally 0.002 * 1750 = 3.5 -> 4 (half_up) / 4 (half_even, 4 is even): the scopes agree.
    both = {"f1": {"Benign": 750}, "f2": {"Benign": 1000}}
    assert d.d1(both, {"Benign": 4})["outcome"] == "both"
    # 400 + 400 per-file = 1 + 1 = 2 but 0.002 * 800 = 1.6 -> 2: also both; use 300 + 300:
    # per-file 0.6 -> 1 each = 2, global 1.2 -> 1.
    split = {"f1": {"Benign": 300}, "f2": {"Benign": 300}}
    assert d.d1(split, {"Benign": 2})["outcome"] == "per-file only"
    assert d.d1(split, {"Benign": 1})["outcome"] == "global only"
    r = d.d1(split, {"Benign": 5})
    assert r["outcome"] == "neither" and r["exact_rules"] == []
    assert r["closest_misses"] and r["closest_misses"][0]["diff"] == {"Benign": -3}
    assert r["scopes_discriminated"] is False
    assert d.d1(split, {"Benign": 2})["scopes_discriminated"] is True


def test_d1_exact_requires_absent_classes_to_be_zero(d: ModuleType) -> None:
    cells = {"f": {"Benign": 10_000, "Bot": 300}}  # 0.002 * 300 = 0.6 -> 1, but T has no Bot
    r = d.d1(cells, table={"Benign": 20})
    assert r["exact_rules"] == [] and r["rules"]["global/half_up"]["diff"] == {"Bot": 1}
    cells = {"f": {"Benign": 10_000, "Bot": 249}}  # 0.498 -> 0 -> dropped -> matches
    assert len(d.d1(cells, table={"Benign": 20})["exact_rules"]) == 4


def test_ties_are_found_and_make_the_roundings_differ_when_k_is_even(d: ModuleType) -> None:
    # 250 -> 0.5 (k = 0, even: the roundings differ), 1,250 -> 2.5 (k = 2: differ),
    # 4,750 -> 9.5 (k = 9, odd: both give 10). All three are 250 mod 500.
    cells = {"f1": {"Benign": 250, "Bot": 749}, "f2": {"Benign": 1_250, "Bot": 4_750}}
    r = d.d1(cells, {"Benign": 5})
    tie = {(t["file"], t["category"], t["n"]): t for t in r["ties"]}
    assert set(tie) == {("f1", "Benign", 250), ("f2", "Benign", 1_250), ("f2", "Bot", 4_750)}
    assert tie[("f1", "Benign", 250)]["roundings_differ"] is True
    assert tie[("f2", "Bot", 4_750)]["roundings_differ"] is False
    assert (tie[("f2", "Bot", 4_750)]["half_up"], tie[("f2", "Bot", 4_750)]["half_even"]) == (
        10,
        10,
    )
    assert r["roundings_coincide"]["per-file"] is False
    assert r["rules"]["per-file/half_up"]["counts"]["Benign"] == 1 + 3  # 0.5 -> 1 ; 2.5 -> 3
    assert (
        r["rules"]["per-file/half_even"]["counts"].get("Benign", 0) == 0 + 2
    )  # 0.5 -> 0 ; 2.5 -> 2
    assert d.d1({"f": {"Benign": 249}}, {})["ties"] == []


def test_artifact_pseudo_class_rounds_to_zero(d: ModuleType) -> None:
    ap = d.artifact_pseudo_class()
    assert ap["sizes"] == [1, 25, 33, 59] and ap["all_zero"] is True
    assert round_count(0.002, 250, "half_up") == 1  # while a class of 250 would not


def test_d2_lists_intervals_and_uniqueness(d: ModuleType) -> None:
    cells = {"f": {"Benign": 500_000, "Bot": 10_000}}
    r = d.d2(cells, {"Benign": 1000, "Bot": 20})  # exactly f = 0.002
    iv = r["combinations"]["global/half_up"]["f_intervals"]
    assert any(lo <= 0.002 <= hi for lo, hi in iv)
    assert d.intervals([100, 101, 102, 200]) == [[0.001, 0.00102], [0.002, 0.002]]
    assert (
        d.d2(cells, {"Benign": 3, "Bot": 3})["combinations"]["global/half_up"]["f_intervals"] == []
    )
    assert r["grid"] == [0.001, 0.004, 1e-05]


def test_row_digest_normalises_negative_zero_and_includes_label(d: ModuleType) -> None:
    f = np.array([[0.0, 1.0], [-0.0, 1.0], [0.0, 1.0]])
    h = d.row_digests(f, np.array([0, 0, 1]))
    assert h[0] == h[1] and h[0] != h[2] and len(h[0]) == 16


def _frame(rows: list[tuple[float, float, str]]) -> pd.DataFrame:
    labels = [cat for _, _, cat in rows]
    frame = pd.DataFrame(
        {
            "Dst Port": [a for a, _, _ in rows],
            "Protocol": [b for _, b, _ in rows],
            "attack_category": pd.Categorical(labels, categories=list(c.CATEGORIES)),
            "label": [int(x != "Benign") for x in labels],
            "Timestamp": "02/03/2018 08:47:38",
            "source_file": "f",
        }
    )
    return frame


def test_clean_sample_drops_nan_inf_then_duplicates_keeping_first(d: ModuleType) -> None:
    rows = [
        (1.0, 2.0, "Benign"), (1.0, 2.0, "Benign"),  # duplicate
        (1.0, 2.0, "Bot"),  # same features, different label: kept (label is in the key)
        (np.inf, 2.0, "Benign"), (3.0, np.nan, "Bot"),  # dropped
        (4.0, 5.0, "Bot"), (4.0, 5.0, "Bot"),  # duplicate
        (0.0, 0.0, "Benign"), (-0.0, 0.0, "Benign"),  # equal after -0.0 normalisation
    ]  # fmt: skip
    r = d.clean_sample(_frame(rows), ["Dst Port", "Protocol"])
    assert r["n_s1"] == 9 and r["dropped_nan_inf"] == 2 and r["duplicates_removed"] == 3
    assert r["n"] == 4 and r["benign"] == 2 and r["attack"] == 2 and r["two_x_benign"] == 4
    assert r["attack_share"] == 0.5
    assert r["gap_benign_vs_fig7"] == 2 - 26_400 and r["gap_attack_vs_fig7"] == 2 - 4_600
    assert r["gap_n_vs_f4"] == 51_941 - 4 and r["gap_share_vs_f4"] == pytest.approx(
        0.5 - 7759 / 15583
    )
    # Timestamp and source_file differ nowhere here, but they are not in the key either way:
    f2 = _frame(rows[:2])
    f2.loc[1, "Timestamp"] = "03/03/2018 00:00:00"
    assert d.clean_sample(f2, ["Dst Port", "Protocol"])["duplicates_removed"] == 1


def _scan_fixture(tmp_path: Path) -> tuple[object, ModuleType | None]:
    return None, None


def test_scan_and_d0_against_table2_on_synthetic_files(tmp_path: Path, d: ModuleType) -> None:
    header = ",".join(
        ["Dst Port", "Protocol", "Timestamp", *[f"Feat {i}" for i in range(76)], "Label"]
    )
    rows = {stem: [_row("Benign"), _row("Benign", port="9")] for stem in c.STEMS}
    rows[c.STEMS[2]] = [_row("Benign"), header, _row("DoS attacks-Hulk")]
    cfg = _fixture(tmp_path, rows)
    scan = d.scan_real(cfg, chunk_rows=2)
    assert scan.artifacts[c.STEMS[2]] == 1 and scan.artifacts[c.STEMS[0]] == 0
    assert scan.rows[c.STEMS[2]] == 2 and scan.by_cat[c.STEMS[0]] == {"Benign": 2}
    assert scan.by_cat[c.STEMS[2]] == {"Benign": 1, "DoS attacks-Hulk": 1}
    assert scan.by_type[c.STEMS[2]]["DoS attacks-Hulk"] == 1
    r0 = d.d0(scan)
    assert r0["data_rows_total"] == 9 * 2 + 2 and r0["header_lines_total"] == 1
    assert r0["totals_vs_paper"]["data_rows_minus_table2_sum"] == 20 - 16_233_002
    # Label cells exist for the files where Table 2 prints one or where header lines were found.
    assert [x["file"] for x in r0["label_cells"]] == [c.STEMS[2], c.STEMS[7], c.STEMS[8]]
    assert r0["cells_total"] == len(r0["cells"]) + 3 and r0["cells_equal"] == 1
    assert all(
        x["equal"] is (x["table2"] == x["measured"]) for x in r0["cells"] + r0["label_cells"]
    )
    label_cell = next(x for x in r0["label_cells"] if x["file"] == c.STEMS[2])
    assert label_cell["table2"] == 1 and label_cell["measured"] == 1 and label_cell["equal"]
    ab = r0["artifact_absorption"]
    assert [x["file"] for x in ab] == [c.STEMS[2]] and ab[0][
        "label_cell_equals_header_lines"
    ] is True
    assert r0["global_by_category"]["Benign"] == 19


def test_artifact_absorption_names_the_class_that_is_exactly_off_by_the_lines(
    d: ModuleType,
) -> None:
    stem = c.STEMS[2]
    measured = {k: v for k, v in d.TABLE2[stem].items() if k != "Label"}
    measured["Benign"] -= 1  # Table 2's Benign would be 1 higher than the data: it absorbs it
    by_cat = {s: {k: v for k, v in x.items() if k != "Label"} for s, x in d.TABLE2.items()}
    by_cat[stem] = measured
    scan = d.Scan(
        rows={s: sum(x.values()) for s, x in by_cat.items()},
        artifacts={s: (1 if s == stem else 0) for s in c.STEMS},
        by_type=by_cat,
        by_cat=by_cat,
    )
    ab = d.d0(scan)["artifact_absorption"]
    assert ab[0]["classes_whose_table2_count_exceeds_measured_by_exactly_that"] == ["Benign"]


def test_d3_runs_on_synthetic_files_reads_once_and_reports_gaps(
    tmp_path: Path, d: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows = {
        stem: [_row("Benign", port=str(j % 7)) for j in range(40)] + [_row("Bot", port="1")] * 6
        for stem in c.STEMS
    }
    rows[c.STEMS[4]][3] = _row("Benign", feat0="Infinity")
    cfg = _fixture(tmp_path, rows)
    monkeypatch.setattr(d, "F_FIXED", 0.5)
    scan = d.scan_real(cfg, 7)
    r = d.d3(cfg, scan, [], 7, seeds=[0, 1, 2])
    p = r["pipelines"][0]
    assert p["rules"] == ["per-file/half_up"] and [x["seed"] for x in p["per_seed"]] == [0, 1, 2]
    assert all(x["n_s1"] == sum(p["sampled_counts_s1"].values()) for x in p["per_seed"])
    assert all(
        x["n"] + x["dropped_nan_inf"] + x["duplicates_removed"] == x["n_s1"] for x in p["per_seed"]
    )
    assert all(x["n"] == x["benign"] + x["attack"] for x in p["per_seed"])
    assert p["summary"]["n"]["min"] <= p["summary"]["n"]["max"]
    # identical counts under two roundings are run once and listed together
    r2 = d.d3(cfg, scan, ["global/half_up", "global/half_even"], 7, seeds=[0])
    assert len(r2["pipelines"]) == 1 and r2["pipelines"][0]["rules"] == [
        "global/half_up",
        "global/half_even",
    ]
    # the seeds' samples come from the real streaming sampler: rows equal an in-memory draw
    full = c.load(cfg, 0).frame
    want = stratified_sample(full, "attack_category", 0.5, 1, within="source_file")
    feat = list(c.read_schema(cfg.raw_dir).features)
    assert p["per_seed"][1]["n_s1"] == len(want.frame)
    assert d.clean_sample(want.frame, feat)["n"] == p["per_seed"][1]["n"]


def test_main_exits_1_on_script_failure_and_writes_no_sidecar(
    tmp_path: Path,
    d: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(d, "LOGS", tmp_path / "logs")
    monkeypatch.setattr(sys, "argv", ["x", "--base", str(tmp_path), "--write-sidecar"])
    assert d.main() == 1
    assert "SCRIPT FAILURE" in capsys.readouterr().err
    assert not (tmp_path / "logs").exists()


def test_main_is_read_only_by_default_and_exit_0(
    tmp_path: Path,
    d: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    cfg = _fixture(tmp_path, {s: [_row("Benign")] * 30 for s in c.STEMS})
    hashes = {n: d.sha256_of(tmp_path / n) for n in c.FILES}
    prov = tmp_path / "prov.json"
    prov.write_text(
        json.dumps(
            {"accepted_set": {"files": [{"name": n, "sha256": h} for n, h in hashes.items()]}}
        )
    )
    monkeypatch.setattr(d, "PROVENANCE", prov)
    monkeypatch.setattr(d, "LOGS", tmp_path / "logs")
    monkeypatch.setattr(d, "SEEDS", [0, 1])
    monkeypatch.setattr(sys, "argv", ["x", "--base", str(tmp_path), "--chunk-rows", "11"])
    assert d.main() == 0
    out = capsys.readouterr().out
    assert "D1 VERDICT" in out and "sidecar: not written" in out and cfg.raw_dir == tmp_path
    assert not (tmp_path / "logs").exists()
    monkeypatch.setattr(sys, "argv", ["x", "--base", str(tmp_path), "--write-sidecar"])
    assert d.main() == 0
    side = list((tmp_path / "logs").glob("data_cse_cic_ids2018_*.json"))
    assert len(side) == 1 and len(side[0].stem.rsplit("_", 1)[1]) == 16
    data = json.loads(side[0].read_text())
    assert {"D0", "D1", "D2", "D3", "data_sha256", "script_sha256", "machine"} <= set(data)
    assert data["machine"]["peak_rss_bytes"] > 0
