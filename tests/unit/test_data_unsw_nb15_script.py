"""The pre-registered D0-D2 script, exercised on synthetic files only (no real counts)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest
from test_unsw_nb15 import _features_file, _partition_line, _raw_line, _write

from apt_ids.data import unsw_nb15 as u
from apt_ids.data.sampling import round_count

SCRIPT = Path(__file__).resolve().parents[2] / "docs" / "evidence" / "data_unsw_nb15.py"


@pytest.fixture(scope="module")
def d() -> ModuleType:
    spec = importlib.util.spec_from_file_location("data_unsw_nb15", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["data_unsw_nb15"] = mod
    spec.loader.exec_module(mod)
    return mod


def _make(tmp: Path) -> None:
    """Training: 4 Generic (rows 1,2 identical features), 2 Normal, 1 Backdoor; testing: 2 Generic
    (one equals a training Generic), 1 Normal. Raw: file 1 has a NaN row and an inf row."""
    header = ",".join(u.PARTITION_COLUMNS)
    train = [
        ("Generic", 1, "1.5"),
        ("Generic", 1, "1.5"),
        ("Generic", 1, "2.5"),
        ("Generic", 1, "3.5"),
        ("Normal", 0, "4.5"),
        ("Normal", 0, "5.5"),
        ("Backdoor", 1, "6.5"),
    ]
    test = [("Generic", 1, "1.5"), ("Generic", 1, "7.5"), ("Normal", 0, "8.5")]
    n = 0
    for name, rows in zip(u.PARTITION_FILES, (train, test), strict=True):
        lines = [header]
        for cat, label, dur in rows:
            n += 1
            lines.append(_partition_line(n, cat, label, dur=dur))
        _write(tmp / name, lines, bom=True)
    raw = [
        [
            _raw_line("DoS", 1, "1", dur="1.5"),
            _raw_line("", 0, "2", dur="2.5", ct_ftp_cmd=" "),
            _raw_line("", 0, "3", dur="inf"),
            _raw_line("Exploits", 1, "4", dur="4.5"),
        ],
        [_raw_line("Exploits", 1, "4", dur="4.5"), _raw_line("DoS", 1, "5", dur="5.5")],
        [_raw_line("", 0, "6", dur="6.5")],
        [_raw_line("", 0, "7", dur="7.5")],
    ]
    for name, lines in zip(u.RAW_FILES, raw, strict=True):
        _write(tmp / name, lines)
    _features_file(tmp / u.FEATURES_FILE)


@pytest.fixture
def cands(d: ModuleType, tmp_path: Path) -> tuple[dict[str, object], int]:
    _make(tmp_path)
    return d.build_candidates(tmp_path)


def test_integer_rounding_equals_round_count(d: ModuleType) -> None:
    assert d.verify_rounding({0, 1, 2, 3, 7, 25, 99, 100, 1_001}) > 0
    ks = d.K_GRID
    for rounding in ("half_up", "half_even"):
        got = d.rounded(ks * 5, rounding)
        assert [round_count(k / 10_000, 5, rounding) for k in ks[:50].tolist()] == got[:50].tolist()


def test_recalled_sums_verified(d: ModuleType) -> None:
    assert all(d.check_recalled().values())
    assert sum(d.TABLE6.values()) == d.TABLE6_TOTAL == 80_960


def test_candidates_and_boundary(cands: tuple[dict[str, object], int]) -> None:
    c, boundary = cands
    assert boundary == 1
    assert (c["C1"].n_s0, c["C2"].n_s0, c["C3"].n_s0, c["C4"].n_s0) == (7, 3, 10, 7)  # type: ignore[attr-defined]
    assert c["C4"].n_dropped_naninf == 2  # type: ignore[attr-defined]  # inf row + blank cell
    assert c["C4"].naninf_by_column["dur"]["inf"] == 1  # type: ignore[attr-defined]


def test_pipelines_a0_a1_a2(d: ModuleType, cands: tuple[dict[str, object], int]) -> None:
    cd = cands[0]["C1"]
    g, n = d.CAT_INDEX["Generic"], d.CAT_INDEX["Normal"]
    a0 = cd.cells(cd.mask("A0", None))  # type: ignore[attr-defined]
    assert (a0[0, g], a0[0, n], a0[0, d.CAT_INDEX["Backdoor"]]) == (4, 2, 0)
    # K1: the duplicated Generic pair collapses.
    a1 = cd.cells(cd.mask("A1", "K1"))  # type: ignore[attr-defined]
    a2 = cd.cells(cd.mask("A2", "K2"))  # type: ignore[attr-defined]
    assert (a1[0, g], a1[0, n]) == (3, 2) and (a2[0, g], a2[0, n]) == (3, 2)
    # C3: the training/testing duplicate (dur 1.5) is removed across files, first occurrence kept.
    c3 = cands[0]["C3"]
    a1_c3 = c3.cells(c3.mask("A1", "K1"))  # type: ignore[attr-defined]
    assert a1_c3[:, g].tolist() == [3, 1]  # the test file keeps only dur 7.5


def test_d1_finds_a_planted_rule_and_d2_range(
    d: ModuleType, cands: tuple[dict[str, object], int], monkeypatch: pytest.MonkeyPatch
) -> None:
    c = cands[0]
    # Plant: T = round_half_up(0.5 * counts) of C1's A0 pipeline over CAT7.
    a0 = c["C1"].cells(c["C1"].mask("A0", None))[0]  # type: ignore[attr-defined]
    counts = [int(a0[d.CAT_INDEX[x]]) for x in d.CAT7]
    target = np.array([round_count(0.5, n, "half_up") for n in counts], dtype=np.int64)
    monkeypatch.setattr(d, "T_VEC", target)
    d1, _ = d.run_d1(c)
    hits = [h for h in d1["hits"] if h["candidate"] == "C1" and h["family"] == "B"]
    assert d1["verdict"] == "EXACT-FOUND"
    assert any(
        h["f"] == 0.5 and h["rounding"] == "half_up" and h["scope"] == "global" for h in hits
    )
    # D2 on the same data: widen the target so the A0 pipeline of C1 (6 rows) is in range.
    monkeypatch.setattr(d, "D2_N_RANGE", (6, 6))
    monkeypatch.setattr(d, "D2_SHARE", 4 / 6)
    d2 = d.run_d2(c, d1)
    assert d2["verdict"] == "SUPPORTED"
    assert any(r["candidate"] == "C1" and r["pipeline"] == "A0" for r in d2["hits"])
    assert any("Pi*" in r["pipeline"] for r in d2["pipelines"])  # Pi* variants were enumerated


def test_d1_not_found_on_unmatched_target(
    d: ModuleType, cands: tuple[dict[str, object], int]
) -> None:
    d1, _ = d.run_d1(cands[0])
    assert d1["verdict"] == "NOT-FOUND" and d1["hits"] == []
    assert d1["closest"]["C1/A0"]["max_abs"] > 0
    d2 = d.run_d2(cands[0], d1)
    assert d2["verdict"] == "REFUTED"


def test_d0_summary_shape(d: ModuleType, cands: tuple[dict[str, object], int]) -> None:
    out = d.run_d0(cands[0], cands[1], d.check_recalled())
    assert out["cells_total"] == 30 and out["boundary_dropped"] == 1
    assert out["candidates"]["C1"]["s0"]["label0_category_not_normal"] == 0
