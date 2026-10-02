#!/usr/bin/env python3
"""Re-derive every [PAPER-ARITHMETIC] claim in the session-2 amendments (stdlib only).

Inputs are numbers printed in Saini et al. (2023) -- transcribed in the constants below
and in ../../RESULTS.md (paper_reported rows). Nothing here is measured by us.
Every claim is ASSERTED; a failing claim must NOT be written into the docs as true.
Run: python docs/evidence/paper_arithmetic.py   (exit 0 = all claims hold)
"""

from __future__ import annotations

import math
import re
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "RESULTS.md"
_lines: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    _lines.append(f"  [{'ok' if ok else 'FAIL'}] {label}" + (f"  {detail}" if detail else ""))
    assert ok, f"FAILED: {label} {detail}"


def parse_results() -> dict[tuple[str, str], dict[str, float]]:
    """(dataset, model) -> metrics, for paper_reported rows carrying a full Table 7-10 row."""
    out: dict[tuple[str, str], dict[str, float]] = {}
    for ln in RESULTS.read_text().splitlines():
        parts = [p.strip() for p in ln.split("|")]
        if len(parts) < 7 or not parts[1].startswith("detection/") or parts[4] != "paper_reported":
            continue
        kv = dict(re.findall(r"(\w+)=([0-9.]+)", parts[3]))
        if "f1" in kv and "tnr" in kv:  # full table row (excludes the three §5.1 prose rows)
            out[(parts[1].split("/")[1], parts[2])] = {k: float(v) for k, v in kv.items()}
    return out


# ---------------------------------------------------------------- F1 / F4: confusion matrices
# (TN, FP, FN, TP), legend AUC, appendix A of the session-2 prompt (paper Figs 11-24)
CM = {
    "cse hybrid": ((7783, 41, 128, 7631), 0.9891314),
    "cse rf": ((7792, 32, 177, 7582), 0.9865489),
    "cse knn": ((7713, 111, 138, 7621), 0.9840135),
    "cic17 hybrid": ((13283, 16, 7, 13410), 0.9991376),
    "nsl hybrid": ((9243, 58, 73, 7958), 0.9923372),
    "unsw hybrid": ((5390, 301, 68, 7022), 0.9687592),
}
TEST_N = {"cse": 15583, "cic17": 26716, "nsl": 17332, "unsw": 12781}


def f1_auc_is_balanced_accuracy() -> None:
    _lines.append("F1  paper AUC legend == (TPR+TNR)/2 from the hard-label confusion matrix")
    for name, ((tn, fp, fn, tp), auc) in CM.items():
        ba = (tp / (tp + fn) + tn / (tn + fp)) / 2
        check(name, abs(ba - auc) < 1e-6, f"BA={ba:.7f} legend={auc:.7f}")
    for ds, n in TEST_N.items():
        (tn, fp, fn, tp), _ = CM[f"{ds} hybrid"]
        check(f"{ds} hybrid matrix sums to {n}", tn + fp + fn + tp == n)


def f1_recall_exceeds_both(res: dict) -> None:
    _lines.append("F1  (weak support) hybrid recall > standalone RF and XGB recall, all 4 datasets")
    for ds in ("cse-cic-ids2018", "cic-ids2017", "nsl-kdd", "unsw-nb15"):
        h, rf, xg = (res[(ds, m)]["rec"] for m in ("hybrid-rf-xgb", "random-forest", "xgboost"))
        check(ds, h > rf and h > xg, f"hyb={h} rf={rf} xgb={xg}")


# ---------------------------------------------------------------- F2
def f2_dl_rows_impossible(res: dict) -> None:
    _lines.append("F2  CNN/ANN/MLP: accuracy-implied vs precision-implied prevalence")
    want = {"cnn": (0.992, 0.219), "ann": (0.994, 0.188), "mlp": (1.000, 0.228)}
    for m, (p_acc_w, p_prec_w) in want.items():
        r = res[("cse-cic-ids2018", m)]
        tpr, tnr, fpr, acc, prec = r["rec"], r["tnr"], r["fpr"], r["acc"], r["prec"]
        p_acc = (acc - tnr) / (tpr - tnr)  # Acc = p*TPR + (1-p)*TNR
        odds = prec * fpr / ((1 - prec) * tpr)  # Prec = p*TPR / (p*TPR + (1-p)*FPR)
        p_prec = odds / (1 + odds)
        check(
            m,
            abs(p_acc - p_acc_w) < 6e-4
            and abs(p_prec - p_prec_w) < 6e-4
            and abs(p_acc - p_prec) > 0.5,
            f"p_acc={p_acc:.4f} p_prec={p_prec:.4f}",
        )
    for ds in ("cic-ids2017", "nsl-kdd", "unsw-nb15"):
        for m in want:
            check(f"{m} {ds} == Table 7 row", res[(ds, m)] == res[("cse-cic-ids2018", m)])


def f2_f1_violations(res: dict) -> None:
    _lines.append("F2  Eq. 4 check over all paper_reported table rows (tol 0.0015)")
    check("56 table rows parsed", len(res) == 56, f"n={len(res)}")
    bad = {}
    for (ds, m), r in res.items():
        f1 = 2 * r["prec"] * r["rec"] / (r["prec"] + r["rec"])
        if abs(f1 - r["f1"]) > 0.0015:
            bad[(ds, m)] = (round(f1, 4), r["f1"])
    check(
        "exactly two violations",
        set(bad) == {("unsw-nb15", "logistic-regression"), ("unsw-nb15", "knn")},
        str(bad),
    )
    check(
        "LR  Eq.4=0.9666 printed 0.9966",
        bad[("unsw-nb15", "logistic-regression")] == (0.9666, 0.9966),
    )
    check("KNN Eq.4=0.9593 printed 0.9553", bad[("unsw-nb15", "knn")] == (0.9593, 0.9553))


# ---------------------------------------------------------------- F3a
T2 = {  # per-class totals across Table 2's 10 files (appendix B), Table 3 counts
    "Benign": (13_484_708, 26_969),
    "DDOS-HOIC": (686_012, 1_372),
    "DDoS-LOIC-HTTP": (576_191, 1_152),
    "DoS-Hulk": (461_912, 924),
    "Bot": (286_191, 572),
    "FTP-BruteForce": (193_360, 387),
    "SSH-Bruteforce": (187_589, 375),
    "Infiltration": (161_934, 324),
    "SlowHTTPTest": (139_890, 280),
    "GoldenEye": (41_508, 83),
    "Slowloris": (10_990, 22),
    "LOIC-UDP": (1_730, 3),
    "BruteForce-Web": (611, 1),
    "XSS": (230, 0),
    "SQL": (87, 0),
}
PER_FILE_SPLIT = {
    "Infiltration": (68_871, 93_063),
    "BruteForce-Web": (249, 362),
    "XSS": (79, 151),
    "SQL": (34, 53),
}
FILE_ROWS = [1_048_575] * 7 + [7_948_748, 613_104, 331_125]


def rnd(x: int) -> int:  # round-half-up of 0.002*x in integer arithmetic (no float ties)
    return (2 * x + 500) // 1000


def f3a_cse_sampling() -> None:
    _lines.append("F3a CSE-CIC-IDS2018: round(0.002 x class total) == Table 3")
    for k, (tot, t3) in T2.items():
        check(f"{k:15s} {tot:>10,} -> {rnd(tot)}", rnd(tot) == t3)
    check("Table 3 sums to 32,464", sum(t for _, t in T2.values()) == 32_464)
    floor_off = [k for k, (tot, t3) in T2.items() if tot * 2 // 1000 != t3]
    check("floor() mismatches 5 rows", len(floor_off) == 5, str(floor_off))
    for k, (a, b) in PER_FILE_SPLIT.items():
        check(f"per-file == per-class for {k}", rnd(a) + rnd(b) == rnd(T2[k][0]) == T2[k][1])
    check("XSS and SQL round to 0", rnd(230) == 0 and rnd(87) == 0)
    check("Table 2 file rows sum to 16,233,002", sum(FILE_ROWS) == 16_233_002)
    cls = sum(t for t, _ in T2.values())
    check(
        "file-row total - class total == 1+33+25 stray 'Label' header rows",
        16_233_002 - cls == 1 + 33 + 25,
        f"class_sum={cls:,} diff={16_233_002 - cls}",
    )
    check(
        "0.002 x 16,233,002 ~ 32,466 (not the 16,228,322 figure)",
        round(0.002 * 16_233_002) == 32_466 and round(0.002 * 16_228_322) == 32_457,
    )
    # Tables 2-6 are PRE-cleaning counts, so the Tomek-pair count is N_b - 25,971 with N_b the
    # post-cleaning benign count: unknown here, bounded only by Fig 7 (~26.4k, read from bars).
    check("both balanced classes equal (25,971 each): 2 x 25,971 == 51,942", 2 * 25_971 == 51_942)
    check(
        "N_b - 25,971 is unknown; Table 3's 26,969 is only an upper bound on N_b",
        26_969 - 25_971 > 0,
    )


# ---------------------------------------------------------------- F3b / F3c  (arithmetic only)
def f3b_cic17_external_part() -> None:
    _lines.append("F3b CIC-IDS2017: round(0.02 x count) vs Table 4, for the [EXTERNAL] counts only")
    for k, full, t4 in [
        ("DDoS", 128_027, 2_561),
        ("DoS Hulk", 231_073, 4_621),
        ("slowloris", 5_796, 116),
        ("Slowhttptest", 5_499, 110),
        ("GoldenEye", 10_293, 206),
        ("Heartbleed", 11, 0),
    ]:
        check(f"{k} {full:,} -> {t4}", (2 * full + 50) // 100 == t4)


def f3c_nsl_arithmetic() -> None:
    _lines.append("F3c NSL-KDD: arithmetic on RECALLED counts (hypothesis only, not evidence)")
    comb = [77_054, 53_385, 14_077, 3_749, 252]
    check(
        "recalled Train+ and Test+ add to combined",
        [
            a + b
            for a, b in zip(
                [67_343, 45_927, 11_656, 995, 52], [9_711, 7_458, 2_421, 2_754, 200], strict=True
            )
        ]
        == comb,
    )
    check(
        "Table 5 total 59,406 vs 0.4 x 148,517 = 59,406.8",
        sum(comb) == 148_517 and abs(0.4 * 148_517 - 59_406.8) < 1e-9,
    )
    t5 = [30_821, 21_354, 5_630, 1_500, 101]
    check(
        "each class within 1 row of 0.4x",
        all(abs(0.4 * c - t) <= 1 for c, t in zip(comb, t5, strict=True)),
    )
    check(
        "rounding not uniform (floor,floor,floor,ceil,ceil)",
        [math.floor(0.4 * c) == t for c, t in zip(comb, t5, strict=True)]
        == [True, True, True, False, False],
    )


# ---------------------------------------------------------------- F4
def f4_prevalence_and_n() -> None:
    _lines.append("F4  test prevalence, sigma, and n range under n_test = ceil(0.3 n)")
    want_prev = {"cse": 0.498, "cic17": 0.502, "nsl": 0.463, "unsw": 0.555}
    for ds, n in TEST_N.items():
        (tn, fp, fn, tp), _ = CM[f"{ds} hybrid"]
        prev, sigma = (tp + fn) / n, math.sqrt(0.25 / n)
        z = abs(prev - 0.5) / sigma
        check(f"{ds:5s} prevalence {prev:.3f}  |z|={z:.1f}", abs(prev - want_prev[ds]) < 5e-4)
        if ds in ("nsl", "unsw"):
            check(f"{ds} >= 9 sigma from 0.5", z >= 9)
        else:
            check(f"{ds} within 1 sigma-ish of 0.5 (|z|<1)", z < 1)
    want_rng = {
        "cse": (51_941, 51_943),
        "cic17": (89_051, 89_053),
        "nsl": (57_771, 57_773),
        "unsw": (42_601, 42_603),
    }
    for ds, t in TEST_N.items():
        ns = [n for n in range(int(t / 0.3) - 10, int(t / 0.3) + 10) if -(-3 * n // 10) == t]
        check(f"{ds:5s} n in [{ns[0]:,}, {ns[-1]:,}]", (ns[0], ns[-1]) == want_rng[ds])
    check("CSE paper n=51,942 lies in range and gives 15,583", -(-3 * 51_942 // 10) == 15_583)
    check("UNSW: 61,472 + 19,488 = 80,960 (Table 6)", 61_472 + 19_488 == 80_960)
    pos = CM["unsw hybrid"][0][3] + CM["unsw hybrid"][0][2]
    check(
        "UNSW test positives 7,090 -> ~23.6k positives overall"
        " (arithmetic only; Table 6 is pre-cleaning)",
        pos == 7_090 and round(pos / 0.3) == 23_633 and round(pos / 0.3) < 61_472,
    )


def main() -> None:
    res = parse_results()
    f1_auc_is_balanced_accuracy()
    f1_recall_exceeds_both(res)
    f2_dl_rows_impossible(res)
    f2_f1_violations(res)
    f3a_cse_sampling()
    f3b_cic17_external_part()
    f3c_nsl_arithmetic()
    f4_prevalence_and_n()
    print("\n".join(_lines))
    print(f"\nALL {sum(1 for ln in _lines if ln.startswith('  ['))} CHECKS PASSED")


if __name__ == "__main__":
    main()
