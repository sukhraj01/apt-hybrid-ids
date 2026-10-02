#!/usr/bin/env python3
"""CIC-IDS2017 Table 4 / sampling-rule checks D0-D3. PRE-REGISTERED, written before this script was
run on the real data (session 2026-10-02-15, M2c). The criteria below are fixed by the planner; a
NOT-EXACT outcome is a finished, successful result. No variants, no widened ranges, no retuning;
follow-up ideas become open questions, not extra runs.

Notation. T_c = paper Table 4 [PDF-CHECKED, re-read from the PDF in this session]:
Benign 45,461; DoS Hulk 4,621; PortScan 3,179; DDoS 2,561; DoS GoldenEye 206; FTP-Patator 159;
SSH-Patator 118; DoS slowloris 116; DoS Slowhttptest 110; Bot 39; Web Attack-Brute Force 30;
Web Attack-XSS 13; Infiltration 1; total 56,614 (checked in the script). Web Attack-Sql Injection
and Heartbleed are absent from Table 4 (count 0). N_c = global count of canonical class c in S0
(the eight day files concatenated by apt_ids.data.cic_ids2017.load, never sampled); N_{f,c} = count
in source file f. Canonical names are the loader's attack_category (DEV-21).

[RECALLED] counts (the planner's memory; the script checks that they add up, and compares them with
the data in D0). Global: Benign 2,273,097; DoS Hulk 231,073; PortScan 158,930; DDoS 128,027; DoS
GoldenEye 10,293; FTP-Patator 7,938; SSH-Patator 5,897; DoS slowloris 5,796; DoS Slowhttptest 5,499;
Bot 1,966; Web Attack-Brute Force 1,507; Web Attack-XSS 652; Infiltration 36; Web Attack-Sql
Injection 21; Heartbleed 11; total 2,830,743. Per file: Monday Benign 529,918. Tuesday Benign
432,074, FTP-Patator 7,938, SSH-Patator 5,897. Wednesday Benign 440,031, DoS Hulk 231,073, DoS
GoldenEye 10,293, DoS slowloris 5,796, DoS Slowhttptest 5,499, Heartbleed 11. Thursday morning
Benign 168,186, Web Attack-Brute Force 1,507, Web Attack-XSS 652, Web Attack-Sql Injection 21.
Thursday afternoon Benign 288,566, Infiltration 36. Friday morning Benign 189,067, Bot 1,966.
Friday PortScan Benign 127,537, PortScan 158,930. Friday DDoS Benign 97,718, DDoS 128,027. File row
counts: Monday 529,918; Tuesday 445,909; Wednesday 692,703; Thursday morning 170,366; Thursday
afternoon 288,602; Friday morning 191,033; Friday PortScan 286,467; Friday DDoS 225,745.

D0 (informational, runs first). Per file and global counts by raw attack_type (the stripped Label)
and by canonical category; equal / not equal against the recalled count per cell; per file, the
number of rows holding NaN or +-inf in any feature (Tables 2-6 are pre-cleaning counts, so this is
information only).

D1 (verdict). f = 0.02. Four rules: scope {global, per-file} x rounding {half_up, half_even}, per
canonical category, with the Q6 sampling rule (apt_ids.data.sampling.round_count on exact decimals;
the counts are computed by arithmetic on the cell counts; a class that rounds to 0 is dropped; a
class missing from Table 4 counts as 0). global: round(0.02 * N_c); per-file: the sum over files of
round(0.02 * N_{f,c}). A rule is EXACT iff its count equals T_c for every class (Table 4's 13 plus
the two absent ones at 0). The script prints EXACT / NOT-EXACT per rule with the per-class
differences. Pre-registered prediction (from the recalled counts): every attack class sits in one
file, so global and per-file agree on all attack classes; no 0.02 * count lies on a .5 tie, so the
two roundings coincide; the scopes differ only in Benign: per-file 45,461, global 45,462. Hence:
Table 4 Benign = 45,461 -> per-file EXACT, global NOT-EXACT; = 45,462 -> global EXACT, per-file
NOT-EXACT; anything else -> all NOT-EXACT. A per-file win rests on ONE discriminating integer (the
Benign count): it is moderate, not strong, confirmation of the post-hoc NSL-KDD finding (DEV-16
Amendment 3).

D2 (informational, no verdict). f = k/10000 for k = 100..400 (f in [0.0100, 0.0400], step 0.0001),
for each scope x rounding: list the f intervals at which the rule matches Table 4 exactly in every
class; say whether (scope, 0.02) is the only exact match inside each scope.

D3 (informational, no verdict). Deterministic baselines for later work. For the rule(s) EXACT in D1
(if none: per-file half_up; rules with identical counts are run once), report the sampled total n
and the attack share (mean of the binary label), then two pipelines. Cleaning = drop every row with
NaN or +-inf in a feature, then drop exact duplicates over feature_columns() plus label (first
occurrence in the S0 row order kept, across files; source_file is never part of the key, DEV-18
Amendment 2 decision 5); rows are compared by 128-bit blake2b digests of their float64 bytes
(-0.0 normalised to 0.0). (a) clean first, then sample (counts by arithmetic; also checked against
stratified_sample for seed 0); (b) sample first (apt_ids.data.sampling.stratified_sample on S0),
then clean, seeds 0-19. For each: n, attack share, the Benign count and 2 x Benign (the size a
fully balanced set would have), and the gap of n, of 2 x Benign and of the share to the F4 target
for CIC-IDS2017: n in [89,051, 89,053] and prevalence 13,417 / 26,716 = 0.50221 (hybrid test
matrix, Figure 19: TP 13,410 + FN 7 positives of 26,716). The gaps are UNEXPLAINED and carried to
M3 (hypothesis H-ST: SMOTETomek). SMOTETomek or any balancing is NOT run here.

Fixed output: verdict lines for D1, the informational tables for D0, D2 and D3, and (with
--write-sidecar only; read-only otherwise)
results/logs/data_cic_ids2017_<first 16 hex of sha256(manifest_sha256 + script_sha256)>.json.
manifest_sha256 = sha256 of the sorted "name:sha256" lines of the eight CSVs; each is also checked
against docs/evidence/provenance/cic_ids2017.json (a mismatch is a script failure, exit 1). The
sidecar records the data file SHA-256s, the script SHA-256, the Python / pandas / numpy versions,
the machine and all numbers. Exit 0 whatever the verdicts; exit 1 only if the script itself fails.
Tag: [VERIFIED-DATA] for what it measures.

Run: .venv/bin/python docs/evidence/data_cic_ids2017.py [--base DIR] [--write-sidecar]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import resource
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from fractions import Fraction
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from pandas.api.types import union_categoricals

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apt_ids.data import cic_ids2017 as c  # noqa: E402
from apt_ids.data.contract import LoaderError  # noqa: E402
from apt_ids.data.sampling import round_count, stratified_sample  # noqa: E402

PROVENANCE = ROOT / "docs" / "evidence" / "provenance" / "cic_ids2017.json"
LOGS = ROOT / "results" / "logs"
DEFAULT_BASE = ROOT / "data" / "raw" / "cic_ids2017"

F_FIXED = 0.02
ROUNDINGS = ("half_up", "half_even")
SCOPES = ("global", "per-file")
GRID_LO, GRID_HI, GRID_DEN = 100, 400, 10_000
SEEDS = list(range(20))
TARGET_N = (89_051, 89_053)
TARGET_SHARE = Fraction(13_417, 26_716)

BENIGN = c.BENIGN_CATEGORY
# Table 4 [PDF-CHECKED]
T_C: dict[str, int] = {
    "Benign": 45_461,
    "DoS Hulk": 4_621,
    "PortScan": 3_179,
    "DDoS": 2_561,
    "DoS GoldenEye": 206,
    "FTP-Patator": 159,
    "SSH-Patator": 118,
    "DoS slowloris": 116,
    "DoS Slowhttptest": 110,
    "Bot": 39,
    "Web Attack-Brute Force": 30,
    "Web Attack-XSS": 13,
    "Infiltration": 1,
}
T_TOTAL = 56_614

STEMS = tuple(Path(n).stem for n in c.FILES)
# [RECALLED] (the planner's memory, from the session prompt)
RECALLED_FILE_ROWS = dict(
    zip(
        STEMS, (529_918, 445_909, 692_703, 170_366, 288_602, 191_033, 286_467, 225_745), strict=True
    )
)
RECALLED_TOTAL = 2_830_743
RECALLED_GLOBAL: dict[str, int] = {
    "Benign": 2_273_097,
    "DoS Hulk": 231_073,
    "PortScan": 158_930,
    "DDoS": 128_027,
    "DoS GoldenEye": 10_293,
    "FTP-Patator": 7_938,
    "SSH-Patator": 5_897,
    "DoS slowloris": 5_796,
    "DoS Slowhttptest": 5_499,
    "Bot": 1_966,
    "Web Attack-Brute Force": 1_507,
    "Web Attack-XSS": 652,
    "Infiltration": 36,
    "Web Attack-Sql Injection": 21,
    "Heartbleed": 11,
}
RECALLED_PER_FILE: dict[str, dict[str, int]] = {
    STEMS[0]: {"Benign": 529_918},
    STEMS[1]: {"Benign": 432_074, "FTP-Patator": 7_938, "SSH-Patator": 5_897},
    STEMS[2]: {
        "Benign": 440_031,
        "DoS Hulk": 231_073,
        "DoS GoldenEye": 10_293,
        "DoS slowloris": 5_796,
        "DoS Slowhttptest": 5_499,
        "Heartbleed": 11,
    },
    STEMS[3]: {
        "Benign": 168_186,
        "Web Attack-Brute Force": 1_507,
        "Web Attack-XSS": 652,
        "Web Attack-Sql Injection": 21,
    },
    STEMS[4]: {"Benign": 288_566, "Infiltration": 36},
    STEMS[5]: {"Benign": 189_067, "Bot": 1_966},
    STEMS[6]: {"Benign": 127_537, "PortScan": 158_930},
    STEMS[7]: {"Benign": 97_718, "DDoS": 128_027},
}

Cells = dict[str, dict[str, int]]  # file stem -> category -> count


def check_recalled_sums() -> None:
    """The recalled counts must add up (script failure otherwise): globally and per file."""
    if sum(RECALLED_GLOBAL.values()) != RECALLED_TOTAL:
        raise RuntimeError("recalled global counts do not sum to the recalled total")
    if sum(RECALLED_FILE_ROWS.values()) != RECALLED_TOTAL:
        raise RuntimeError("recalled file row counts do not sum to the recalled total")
    for f in STEMS:
        if sum(RECALLED_PER_FILE[f].values()) != RECALLED_FILE_ROWS[f]:
            raise RuntimeError(f"recalled per-file counts of {f} do not sum to its row count")
    for cat in RECALLED_GLOBAL:
        if sum(RECALLED_PER_FILE[f].get(cat, 0) for f in STEMS) != RECALLED_GLOBAL[cat]:
            raise RuntimeError(f"recalled per-file counts of {cat} do not sum to the global count")
    if sum(T_C.values()) != T_TOTAL:
        raise RuntimeError("Table 4 counts do not sum to 56,614")


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def verify_files(base: Path) -> tuple[str, dict[str, str]]:
    """SHA-256 of the eight CSVs against the provenance record; returns (manifest hash, hashes)."""
    record = json.loads(PROVENANCE.read_text())
    expected = {x["name"]: x["sha256"] for x in record["accepted_set"]["files"]}
    hashes: dict[str, str] = {}
    for name in c.FILES:
        path = base / c.RAW_SUBDIR / name
        if not path.is_file():
            raise RuntimeError(f"missing data file {path}")
        hashes[name] = sha256_of(path)
        if hashes[name] != expected.get(name):
            raise RuntimeError(f"{name}: SHA-256 {hashes[name]} differs from the provenance record")
    manifest = hashlib.sha256(
        "\n".join(f"{n}:{hashes[n]}" for n in sorted(hashes)).encode()
    ).hexdigest()
    return manifest, hashes


# --------------------------------------------------------------------------- scanning the data


@dataclass
class Scan:
    """Everything the checks need from S0, kept small (no feature matrix is retained)."""

    rows: dict[str, int]
    by_type: Cells  # file -> raw attack_type -> n
    by_cat: Cells  # file -> canonical category -> n
    nan_inf_rows: dict[str, int]
    nan_inf_cols: dict[str, dict[str, int]]  # file -> column -> rows with NaN / +-inf in it
    category: pd.Categorical  # per S0 row
    source: pd.Categorical
    label: np.ndarray
    gid: (
        np.ndarray
    )  # duplicate-group id over the clean rows (first-occurrence order), -1 if unclean


def row_digests(features: np.ndarray, label: np.ndarray) -> list[bytes]:
    """128-bit blake2b digests of the float64 bytes of (features, label); -0.0 becomes 0.0."""
    m = np.empty((len(features), features.shape[1] + 1), dtype=np.float64)
    m[:, :-1] = features
    m[:, -1] = label
    m += 0.0
    size = m.shape[1] * 8
    view = memoryview(m.tobytes())
    return [
        hashlib.blake2b(view[i : i + size], digest_size=16).digest()
        for i in range(0, len(m) * size, size)
    ]


def scan_files(frames: Iterable[tuple[str, pd.DataFrame]], feature_cols: list[str]) -> Scan:
    """Scan day frames in order (each an ``apt_ids.data.cic_ids2017.read_file`` frame)."""
    rows: dict[str, int] = {}
    by_type: Cells = {}
    by_cat: Cells = {}
    nan_rows: dict[str, int] = {}
    nan_cols: dict[str, dict[str, int]] = {}
    cats: list[pd.Categorical] = []
    srcs: list[np.ndarray] = []
    labels: list[np.ndarray] = []
    clean_masks: list[np.ndarray] = []
    digests: list[bytes] = []
    for k, (stem, df) in enumerate(frames):
        feat = df[feature_cols].to_numpy(dtype=np.float64)
        finite = np.isfinite(feat)
        clean = finite.all(axis=1)
        rows[stem] = len(df)
        by_type[stem] = {
            str(a): int(n) for a, n in df[c.ATTACK_TYPE_COLUMN].value_counts().items() if n
        }
        by_cat[stem] = {
            str(a): int(n) for a, n in df[c.CATEGORY_COLUMN].value_counts().items() if n
        }
        nan_rows[stem] = int((~clean).sum())
        bad_cols = (~finite).sum(axis=0)
        nan_cols[stem] = {col: int(n) for col, n in zip(feature_cols, bad_cols, strict=True) if n}
        label = df[c.LABEL_COLUMN].to_numpy()
        digests.extend(row_digests(feat[clean], label[clean]))
        cats.append(pd.Categorical(df[c.CATEGORY_COLUMN].astype(str)))
        srcs.append(np.full(len(df), k, dtype=np.int8))
        labels.append(label.astype(np.int8))
        clean_masks.append(clean)
    clean_all = np.concatenate(clean_masks)
    codes, _ = pd.factorize(pd.Series(digests, dtype=object))
    gid = np.full(len(clean_all), -1, dtype=np.int64)
    gid[clean_all] = codes
    stems = list(rows)
    return Scan(
        rows=rows,
        by_type=by_type,
        by_cat=by_cat,
        nan_inf_rows=nan_rows,
        nan_inf_cols=nan_cols,
        category=union_categoricals(cats),
        source=pd.Categorical.from_codes(np.concatenate(srcs), pd.Index(stems)),
        label=np.concatenate(labels),
        gid=gid,
    )


def scan_real(base: Path) -> Scan:
    header = c.read_header(base / c.RAW_SUBDIR / c.FILES[0])
    feature_cols = list(header.names[: c.N_FEATURES])
    frames = ((Path(n).stem, c.read_file(base / c.RAW_SUBDIR / n, header)) for n in c.FILES)
    return scan_files(frames, feature_cols)  # one day frame in memory at a time


# ------------------------------------------------------------------------------ the checks


def global_counts(by_cat: Cells) -> dict[str, int]:
    out: dict[str, int] = {}
    for per in by_cat.values():
        for cat, n in per.items():
            out[cat] = out.get(cat, 0) + n
    return out


def rule_counts(by_cat: Cells, scope: str, rounding: str, frac: float) -> dict[str, int]:
    """Counts per canonical class under the Q6 sampling rule; classes rounding to 0 are absent."""
    out: dict[str, int] = {}
    if scope == "global":
        for cat, n in global_counts(by_cat).items():
            k = round_count(frac, n, rounding)  # type: ignore[arg-type]
            if k:
                out[cat] = k
    else:
        for per in by_cat.values():
            for cat, n in per.items():
                k = round_count(frac, n, rounding)  # type: ignore[arg-type]
                if k:
                    out[cat] = out.get(cat, 0) + k
    return out


def diffs(got: dict[str, int], table: dict[str, int]) -> dict[str, int]:
    """Nonzero got - T_c over the union of classes (a class missing from either side is 0)."""
    return {
        cat: got.get(cat, 0) - table.get(cat, 0)
        for cat in sorted(set(got) | set(table))
        if got.get(cat, 0) != table.get(cat, 0)
    }


def d0(scan: Scan) -> dict[str, Any]:
    glob = global_counts(scan.by_cat)
    glob_type = global_counts(scan.by_type)
    cells: list[dict[str, Any]] = []
    for f in STEMS:
        for cat in sorted(set(RECALLED_PER_FILE[f]) | set(scan.by_cat[f])):
            rec, got = RECALLED_PER_FILE[f].get(cat, 0), scan.by_cat[f].get(cat, 0)
            cells.append(
                {"file": f, "category": cat, "recalled": rec, "measured": got, "equal": rec == got}
            )
    for cat in sorted(set(RECALLED_GLOBAL) | set(glob)):
        rec, got = RECALLED_GLOBAL.get(cat, 0), glob.get(cat, 0)
        cells.append(
            {
                "file": "(global)",
                "category": cat,
                "recalled": rec,
                "measured": got,
                "equal": rec == got,
            }
        )
    for f in STEMS:
        rec, got = RECALLED_FILE_ROWS[f], scan.rows[f]
        cells.append(
            {
                "file": f,
                "category": "(file rows)",
                "recalled": rec,
                "measured": got,
                "equal": rec == got,
            }
        )
    rec, got = RECALLED_TOTAL, sum(scan.rows.values())
    cells.append(
        {
            "file": "(global)",
            "category": "(total rows)",
            "recalled": rec,
            "measured": got,
            "equal": rec == got,
        }
    )
    return {
        "per_file_by_category": scan.by_cat,
        "per_file_by_attack_type": scan.by_type,
        "global_by_category": glob,
        "global_by_attack_type": glob_type,
        "file_rows": scan.rows,
        "nan_inf_rows_per_file": scan.nan_inf_rows,
        "nan_inf_rows_total": sum(scan.nan_inf_rows.values()),
        "nan_inf_columns_per_file": scan.nan_inf_cols,
        "cells": cells,
        "cells_equal": sum(1 for x in cells if x["equal"]),
        "cells_total": len(cells),
    }


def d1(by_cat: Cells, table: dict[str, int] = T_C) -> dict[str, Any]:
    rules: dict[str, Any] = {}
    for scope in SCOPES:
        for rounding in ROUNDINGS:
            got = rule_counts(by_cat, scope, rounding, F_FIXED)
            d = diffs(got, table)
            rules[f"{scope}/{rounding}"] = {
                "counts": got,
                "total": sum(got.values()),
                "diff": d,
                "verdict": "NOT-EXACT" if d else "EXACT",
            }
    glob = global_counts(by_cat)
    attack_agree = all(
        rules[f"global/{r}"]["counts"].get(cat, 0) == rules[f"per-file/{r}"]["counts"].get(cat, 0)
        for r in ROUNDINGS
        for cat in glob
        if cat != BENIGN
    )
    rounding_same = all(
        rules[f"{s}/half_up"]["counts"] == rules[f"{s}/half_even"]["counts"] for s in SCOPES
    )
    differ_only_benign = {
        cat
        for cat in glob
        if rules["global/half_up"]["counts"].get(cat, 0)
        != rules["per-file/half_up"]["counts"].get(cat, 0)
    } <= {BENIGN}
    t_benign = table.get(BENIGN)
    pf_benign = rules["per-file/half_up"]["counts"].get(BENIGN)
    gl_benign = rules["global/half_up"]["counts"].get(BENIGN)
    predicted = (
        "per-file EXACT, global NOT-EXACT"
        if t_benign == pf_benign and pf_benign != gl_benign
        else "global EXACT, per-file NOT-EXACT"
        if t_benign == gl_benign and pf_benign != gl_benign
        else "all NOT-EXACT"
    )
    exact = [k for k, v in rules.items() if v["verdict"] == "EXACT"]
    return {
        "f": F_FIXED,
        "table4_benign": t_benign,
        "benign_per_file_half_up": pf_benign,
        "benign_global_half_up": gl_benign,
        "rules": rules,
        "exact_rules": exact,
        "prediction_components": {
            "attack_classes_agree_between_scopes": attack_agree,
            "roundings_coincide": rounding_same,
            "scopes_differ_only_in_benign": differ_only_benign,
        },
        "prediction_for_this_table4_benign": predicted,
        "prediction_holds": (
            predicted == "per-file EXACT, global NOT-EXACT"
            and exact == ["per-file/half_up", "per-file/half_even"]
        )
        or (
            predicted == "global EXACT, per-file NOT-EXACT"
            and exact == ["global/half_up", "global/half_even"]
        )
        or (predicted == "all NOT-EXACT" and not exact),
    }


def intervals(ks: list[int]) -> list[list[float]]:
    out: list[list[float]] = []
    for k in ks:
        if out and k == out[-1][1] + 1:
            out[-1][1] = k
        else:
            out.append([k, k])
    return [[a / GRID_DEN, b / GRID_DEN] for a, b in out]


def d2(by_cat: Cells, table: dict[str, int] = T_C) -> dict[str, Any]:
    combos: dict[str, Any] = {}
    exact_in_scope: dict[str, list[tuple[str, int]]] = {s: [] for s in SCOPES}
    for scope in SCOPES:
        for rounding in ROUNDINGS:
            ks = [
                k
                for k in range(GRID_LO, GRID_HI + 1)
                if not diffs(rule_counts(by_cat, scope, rounding, k / GRID_DEN), table)
            ]
            combos[f"{scope}/{rounding}"] = {"f_intervals": intervals(ks), "grid_points": len(ks)}
            exact_in_scope[scope].extend((rounding, k) for k in ks)
    only = {}
    for scope in SCOPES:
        pts = exact_in_scope[scope]
        only[scope] = bool(pts) and {k for _, k in pts} == {round(F_FIXED * GRID_DEN)}
    return {
        "grid": [GRID_LO / GRID_DEN, GRID_HI / GRID_DEN, 1 / GRID_DEN],
        "combinations": combos,
        "exact_matches_per_scope": {
            s: [[r, k / GRID_DEN] for r, k in v] for s, v in exact_in_scope.items()
        },
        "scope_0.02_is_the_only_exact_f": only,
    }


def residual(n: float, share: float) -> dict[str, float]:
    lo, hi = TARGET_N
    n_res = 0 if lo <= n <= hi else min(abs(n - lo), abs(n - hi))
    return {"n_residual_rows": n_res, "share_residual": share - float(TARGET_SHARE)}


def _summary(ns: list[int], shares: list[float], benign: list[int]) -> dict[str, Any]:
    two_b = [2 * b for b in benign]
    mean_n, mean_share = sum(ns) / len(ns), sum(shares) / len(shares)
    lo, hi = TARGET_N
    return {
        "n_min": min(ns),
        "n_max": max(ns),
        "n_mean": mean_n,
        "share_min": min(shares),
        "share_max": max(shares),
        "benign_min": min(benign),
        "benign_max": max(benign),
        "two_x_benign_min": min(two_b),
        "two_x_benign_max": max(two_b),
        "gap_n_mean": residual(mean_n, mean_share)["n_residual_rows"],
        "gap_share_mean": residual(mean_n, mean_share)["share_residual"],
        "gap_two_x_benign_mean": 0
        if lo <= sum(two_b) / len(two_b) <= hi
        else min(abs(sum(two_b) / len(two_b) - lo), abs(sum(two_b) / len(two_b) - hi)),
    }


def _keep_first(g: np.ndarray) -> np.ndarray:
    """Boolean mask: clean rows (g >= 0) that are the first of their duplicate group in order."""
    return (g >= 0) & ~pd.Series(g).duplicated().to_numpy()


def d3(scan: Scan, exact_rules: list[str]) -> dict[str, Any]:
    rules = exact_rules or ["per-file/half_up"]
    signatures: dict[str, list[str]] = {}
    sig_counts: dict[str, dict[str, int]] = {}
    for r in rules:
        scope, rounding = r.split("/")
        counts = rule_counts(scan.by_cat, scope, rounding, F_FIXED)
        key = json.dumps(counts, sort_keys=True)
        signatures.setdefault(key, []).append(r)
        sig_counts[key] = counts
    light = pd.DataFrame(
        {
            c.CATEGORY_COLUMN: scan.category,
            c.SOURCE_FILE_COLUMN: scan.source,
            c.LABEL_COLUMN: scan.label,
        }
    )
    n_clean = int((scan.gid >= 0).sum())
    keep_a = _keep_first(scan.gid)
    out: dict[str, Any] = {
        "rows_s0": len(light),
        "rows_dropped_nan_inf": int((scan.gid < 0).sum()),
        "rows_clean": n_clean,
        "duplicates_removed_after_nan_inf_drop": n_clean - int(keep_a.sum()),
        "rows_clean_and_unique": int(keep_a.sum()),
        "target_n": list(TARGET_N),
        "target_share": float(TARGET_SHARE),
        "seeds": SEEDS,
        "pipelines": [],
    }
    for key, names in signatures.items():
        scope, rounding = names[0].split("/")
        within = c.SOURCE_FILE_COLUMN if scope == "per-file" else None
        sampled_s1 = sum(sig_counts[key].values())
        attack_s1 = sampled_s1 - sig_counts[key].get(BENIGN, 0)
        # (a) clean first, then sample: counts by arithmetic on the cleaned cell counts
        sub = light[keep_a]
        cells_a: Cells = {}
        sizes = sub.groupby([c.SOURCE_FILE_COLUMN, c.CATEGORY_COLUMN], observed=True).size()
        for (stem, cat), n in sizes.items():
            cells_a.setdefault(str(stem), {})[str(cat)] = int(n)
        counts_a = rule_counts(cells_a, scope, rounding, F_FIXED)
        check = stratified_sample(
            sub, c.CATEGORY_COLUMN, F_FIXED, 0, within=within, rounding=rounding
        )  # type: ignore[arg-type]
        if len(check.frame) != sum(counts_a.values()):
            raise RuntimeError("D3 (a): arithmetic count differs from stratified_sample")
        n_a = sum(counts_a.values())
        benign_a = counts_a.get(BENIGN, 0)
        share_a = (n_a - benign_a) / n_a if n_a else float("nan")
        # (b) sample first, then clean, seeds 0-19
        ns: list[int] = []
        shares: list[float] = []
        benign: list[int] = []
        for seed in SEEDS:
            res = stratified_sample(
                light, c.CATEGORY_COLUMN, F_FIXED, seed, within=within, rounding=rounding
            )  # type: ignore[arg-type]
            pos = res.frame.index.to_numpy()
            keep = _keep_first(scan.gid[pos])
            kept = res.frame[keep]
            ns.append(len(kept))
            shares.append(float(kept[c.LABEL_COLUMN].mean()))
            benign.append(int((kept[c.CATEGORY_COLUMN] == BENIGN).sum()))
        out["pipelines"].append(
            {
                "rules": names,
                "sampled_counts_s1": sig_counts[key],
                "sampled_n_s1": sampled_s1,
                "sampled_attack_share_s1": attack_s1 / sampled_s1 if sampled_s1 else float("nan"),
                "a_clean_then_sample": {
                    "counts": counts_a,
                    "n": n_a,
                    "attack_share": share_a,
                    "benign": benign_a,
                    "two_x_benign": 2 * benign_a,
                    "gap_n": residual(n_a, share_a)["n_residual_rows"],
                    "gap_share": residual(n_a, share_a)["share_residual"],
                    "gap_two_x_benign": 0
                    if TARGET_N[0] <= 2 * benign_a <= TARGET_N[1]
                    else min(abs(2 * benign_a - TARGET_N[0]), abs(2 * benign_a - TARGET_N[1])),
                },
                "b_sample_then_clean": {
                    "n_per_seed": ns,
                    "share_per_seed": shares,
                    "benign_per_seed": benign,
                    **_summary(ns, shares, benign),
                },
            }
        )
    return out


# --------------------------------------------------------------------------------- reporting


def report(r0: dict[str, Any], r1: dict[str, Any], r2: dict[str, Any], r3: dict[str, Any]) -> None:
    print(f"D0 cells equal to the recalled counts: {r0['cells_equal']}/{r0['cells_total']}")
    for cell in r0["cells"]:
        if not cell["equal"]:
            print(
                f"D0   NOT EQUAL {cell['file']} / {cell['category']}: recalled {cell['recalled']:,} measured {cell['measured']:,}"
            )
    print(
        f"D0 rows with NaN or +-inf in a feature: {r0['nan_inf_rows_total']:,} {r0['nan_inf_rows_per_file']}"
    )
    for f in STEMS:
        print(f"D0 {f}: rows {r0['file_rows'][f]:,}  by category {r0['per_file_by_category'][f]}")
    print(f"D0 global by category {r0['global_by_category']}")
    print(f"D0 global by raw attack_type {r0['global_by_attack_type']}")
    for name, v in r1["rules"].items():
        print(
            f"D1 {name:18s} {v['verdict']:10s} total={v['total']:,} Benign={v['counts'].get(BENIGN, 0):,} diff={v['diff']}"
        )
    print(
        f"D1 Table 4 Benign = {r1['table4_benign']:,}; rule Benign: per-file {r1['benign_per_file_half_up']:,}, "
        f"global {r1['benign_global_half_up']:,}"
    )
    print(f"D1 prediction components: {r1['prediction_components']}")
    print(
        f"D1 pre-registered prediction for this Table 4 Benign: {r1['prediction_for_this_table4_benign']}; holds: {r1['prediction_holds']}"
    )
    exact = r1["exact_rules"]
    print(f"D1 VERDICT: EXACT rules = {exact if exact else 'none'}")
    if exact and all(x.startswith("per-file") for x in exact):
        print(
            "D1 NOTE: a per-file win rests on ONE discriminating integer (the Benign count): it is "
            "moderate, not strong, confirmation of the post-hoc NSL-KDD finding."
        )
    for key, v in r2["combinations"].items():
        print(f"D2 {key:18s} f={v['f_intervals']} ({v['grid_points']} grid points)")
    print(
        f"D2 (scope, 0.02) is the only exact f within the scope: {r2['scope_0.02_is_the_only_exact_f']}"
    )
    print(
        f"D3 S0 rows {r3['rows_s0']:,}; dropped NaN/inf {r3['rows_dropped_nan_inf']:,}; duplicates removed "
        f"after that {r3['duplicates_removed_after_nan_inf_drop']:,}; clean and unique {r3['rows_clean_and_unique']:,}"
    )
    for p in r3["pipelines"]:
        a, b = p["a_clean_then_sample"], p["b_sample_then_clean"]
        print(
            f"D3 rules {p['rules']}: sampled n={p['sampled_n_s1']:,} attack share={p['sampled_attack_share_s1']:.4f}"
        )
        print(
            f"D3  (a) clean then sample: n={a['n']:,} share={a['attack_share']:.4f} Benign={a['benign']:,} "
            f"2xBenign={a['two_x_benign']:,}  gaps: n {a['gap_n']:,}, 2xBenign {a['gap_two_x_benign']:,}, share {a['gap_share']:+.4f}"
        )
        print(
            f"D3  (b) sample then clean (seeds 0-19): n=[{b['n_min']:,},{b['n_max']:,}] share=[{b['share_min']:.4f},"
            f"{b['share_max']:.4f}] 2xBenign=[{b['two_x_benign_min']:,},{b['two_x_benign_max']:,}]  mean gaps: "
            f"n {b['gap_n_mean']:,.1f}, 2xBenign {b['gap_two_x_benign_mean']:,.1f}, share {b['gap_share_mean']:+.4f}"
        )
    print(
        f"D3 target n in {list(TARGET_N)}, prevalence {float(TARGET_SHARE):.5f}; every gap above is UNEXPLAINED "
        "and carried to M3 (hypothesis H-ST: SMOTETomek). No balancing was run."
    )


def machine_info() -> dict[str, Any]:
    ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {
        "node": platform.node(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "ram_bytes": ram,
        "peak_rss_bytes": rss if sys.platform == "darwin" else rss * 1024,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--base", default=str(DEFAULT_BASE), help="directory holding MachineLearningCVE/"
    )
    ap.add_argument("--write-sidecar", action="store_true")
    args = ap.parse_args()
    base = Path(args.base)
    try:
        check_recalled_sums()
        manifest, hashes = verify_files(base)
        script_sha = sha256_of(Path(__file__).resolve())
        scan = scan_real(base)
        r0 = d0(scan)
        r1 = d1(scan.by_cat)
        r2 = d2(scan.by_cat)
        r3 = d3(scan, r1["exact_rules"])
    except (RuntimeError, LoaderError, OSError) as exc:
        print(f"SCRIPT FAILURE: {exc}", file=sys.stderr)
        return 1
    report(r0, r1, r2, r3)
    if args.write_sidecar:
        run_hash = hashlib.sha256((manifest + script_sha).encode()).hexdigest()
        sidecar = {
            "script": "docs/evidence/data_cic_ids2017.py",
            "script_sha256": script_sha,
            "manifest_sha256": manifest,
            "data_sha256": hashes,
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "machine": machine_info(),
            "utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tags": ["VERIFIED-DATA"],
            "table4": T_C,
            "recalled_global": RECALLED_GLOBAL,
            "D0": r0,
            "D1": r1,
            "D2": r2,
            "D3": r3,
        }
        LOGS.mkdir(parents=True, exist_ok=True)
        out = LOGS / f"data_cic_ids2017_{run_hash[:16]}.json"
        out.write_text(json.dumps(sidecar, indent=2, sort_keys=True) + "\n")
        print(f"sidecar: {out.relative_to(ROOT)}")
    else:
        print("sidecar: not written (read-only run; pass --write-sidecar)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
