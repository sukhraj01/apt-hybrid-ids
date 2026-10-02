#!/usr/bin/env python3
"""CSE-CIC-IDS2018 Table 3 / sampling-rule checks D0-D3. PRE-REGISTERED, written before this script was
run on the real data (session 2026-10-02-17, M2d). The criteria below are fixed by the planner; a
NOT-EXACT outcome is a finished, successful result. No variants, no widened ranges, no retuning;
follow-up ideas become open questions, not extra runs.

Notation. T_c = paper Table 3 [PDF-CHECKED, re-read from the PDF in this session], in Table 3's class
names: Benign 26,969; DDOS attack-HOIC 1,372; DDoS attacks-LOIC-HTTP 1,152; DoS attacks-Hulk 924; Bot 572;
FTP-BruteForce 387; SSH-Bruteforce 375; Infilteration 324; DoS attacks-SlowHTTPTest 280; DoS
attacks-GoldenEye 83; DoS attacks-Slowloris 22; DoS attacks-LOIC-UDP 3; Brute Force-Web 1; total
32,464 (checked in the script). Brute Force-XSS and SQL Injection are absent from Table 3 (count 0).
N_{f,c} = count of canonical class c in file f, N_c = the global count, both over the data rows of
the ten daily CSVs as streamed by apt_ids.data.cic_ids2018 (repeated header lines removed). Canonical
names are the loader's attack_category (DEV-22). Table 2 [PDF-CHECKED, same re-read] gives per-file
record counts and per-file class counts; they are the constants TABLE2 / TABLE2_RECORDS below
(each file's classes add up to its record count, and the records add up to 16,233,002; checked in
the script, a mismatch is a script failure).

D0 (informational, runs first). One streaming pass over the label column only: per file and global
counts by raw attack_type (the stripped Label) and by canonical category; the number of repeated header
lines per file. Compared with Table 2: per (file, class) cell equal / not equal; per file, data rows and
data rows + header lines against Table 2's record count; and the data rows, and data rows + header
lines, against the paper's two stated totals (16,233,002, the Table 2 sum, and 16,228,322, as stated
in the text). Also compared: the global count per class against the sum of Table 2's cells, and against
the other per-class totals the docs record (Brute Force-XSS 230, SQL Injection 87, all classes 16,232,943).
Informationally, for each file that has header lines: Table 2's own "Label" cell against the measured
number of header lines, and which classes' Table 2 counts exceed the measured ones by exactly that
number (i.e. which class would absorb the header lines if Table 2's classes reconcile only when they
are added).

D1 (verdict). f = 0.002. Four rules: scope {global, per-file} x rounding {half_up, half_even}, per
canonical category, with the Q6 sampling rule (apt_ids.data.sampling.round_count on exact decimals; the
counts are computed by arithmetic on the cell counts; a class that rounds to 0 is dropped; a class
missing from Table 3 counts as 0). global: round(0.002 * N_c); per-file: the sum over files of
round(0.002 * N_{f,c}). A rule is EXACT iff its count equals T_c for every class (Table 3's 13 plus the
two absent ones at 0). Ties ARE possible (0.002 n is k + 0.5 exactly when n = 250 mod 500), so the two
roundings may differ: all four rules are reported, with per-class differences, and the cells that sit
on a tie are listed. The repeated header lines form a pseudo-class that rounds to 0 under every rule
(the script checks 1, 25, 33 and 59 under both roundings), so the artifact treatment cannot change D1.
Outcome, by which scopes have an EXACT rule: "global only", "per-file only", "both" (then the data
cannot discriminate the two scopes: say so) or "neither" (then the closest misses by per-class
difference are recorded as information only). Pre-registered expectation, no winner predicted: F3a says
round(0.002 * N_c) on the true class totals reproduces Table 3, and the per-file rule reproduced Table 5
and Table 4 exactly on NSL-KDD and CIC-IDS2017; the two scopes coincide only if each class lives in one
file or the differences cancel. Reference computation, D1-ref (information, not the verdict): the same
four rules applied to Table 2's own printed per-file cells.

D2 (informational, no verdict). f = k/100000 for k = 100..400 (f in [0.00100, 0.00400], step 0.00001),
for each scope x rounding: list the f intervals at which the rule matches Table 3 exactly in every
class; say whether (scope, 0.002) is the only exact match inside each scope.

D3 (informational, no verdict). The paper's order is sample, then clean. For the rule(s) EXACT in D1 (if
none: per-file half_up; rules with identical counts are run once), for seeds 0-19: sample with the
streaming sampler (apt_ids.data.sampling.sample_streaming_seeds, which reads the data once for all
seeds and equals sample_per_file_streaming / sample_global_streaming per seed), then drop every row
with NaN or +-inf in a feature, then drop exact duplicates over feature_columns() plus label (first
occurrence in S0 order kept; Timestamp and source_file are metadata and never part of the key, DEV-18
Amendment 2 decision 5; rows are compared by 128-bit blake2b digests of their float64 bytes, -0.0
normalised to 0.0). Report per seed and as a range: the sampled n and attack share (S1), the cleaned n,
Benign and attack counts, attack share and 2 x Benign. Compared with: Fig 7 [PDF-CHECKED: read off the
bar heights, the figure prints no values] about 26.4k Benign and about 4.6k attack after cleaning and
before balancing (gap = measured - 26,400 and measured - 4,600); the F4 window for this dataset: n in
[51,941, 51,943] and prevalence 7,759 / 15,583 = 0.49791 (hybrid test matrix, Figure 16: TP 7,631 + FN
128 positives of 15,583), gap of n and of 2 x Benign to the window, gap of the share. All gaps are
UNEXPLAINED and carried to M3 (hypothesis H-ST: SMOTETomek). SMOTETomek or any balancing is NOT run, and
dedupe-before-sample is NOT run: it would need a global hash of all 16.2M rows (infeasible at this
size on the dev box).

Fixed output: verdict lines for D1, the informational tables for D0, D2 and D3, and (with
--write-sidecar only; read-only otherwise)
results/logs/data_cse_cic_ids2018_<first 16 hex of sha256(manifest_sha256 + script_sha256)>.json.
manifest_sha256 = sha256 of the sorted "name:sha256" lines of the ten CSVs; each is also checked
against docs/evidence/provenance/cse_cic_ids2018.json (a mismatch is a script failure, exit 1). The
sidecar records the data file SHA-256s, the script SHA-256, the Python / pandas / numpy versions, the
machine, peak RSS, per-stage run times and all numbers. Exit 0 whatever the verdicts; exit 1 only if
the script itself fails. Tag: [VERIFIED-DATA] for what it measures.

Run: .venv/bin/python docs/evidence/data_cse_cic_ids2018.py [--base DIR] [--chunk-rows N] [--write-sidecar]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import resource
import sys
import time
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apt_ids.data import cic_ids2018 as c  # noqa: E402
from apt_ids.data.contract import LoaderError  # noqa: E402
from apt_ids.data.sampling import round_count, sample_streaming_seeds  # noqa: E402
from apt_ids.util.config import DatasetConfig  # noqa: E402

PROVENANCE = ROOT / "docs" / "evidence" / "provenance" / "cse_cic_ids2018.json"
LOGS = ROOT / "results" / "logs"
DEFAULT_BASE = ROOT / "data" / "raw" / "cse_cic_ids2018"

F_FIXED = 0.002
ROUNDINGS = ("half_up", "half_even")
SCOPES = ("global", "per-file")
GRID_LO, GRID_HI, GRID_DEN = 100, 400, 100_000
SEEDS = list(range(20))
TARGET_N = (51_941, 51_943)
TARGET_SHARE = Fraction(7_759, 15_583)
FIG7_BENIGN, FIG7_ATTACK = 26_400, 4_600  # read off the bars of Figure 7 (approximate)
BENIGN = c.BENIGN_CATEGORY
ARTIFACT_PSEUDO_CLASS_SIZES = (1, 25, 33, 59)

# Table 3 [PDF-CHECKED], Table 3's class names
T_C: dict[str, int] = {
    "Benign": 26_969,
    "DDOS attack-HOIC": 1_372,
    "DDoS attacks-LOIC-HTTP": 1_152,
    "DoS attacks-Hulk": 924,
    "Bot": 572,
    "FTP-BruteForce": 387,
    "SSH-Bruteforce": 375,
    "Infilteration": 324,
    "DoS attacks-SlowHTTPTest": 280,
    "DoS attacks-GoldenEye": 83,
    "DoS attacks-Slowloris": 22,
    "DoS attacks-LOIC-UDP": 3,
    "Brute Force-Web": 1,
}
T_TOTAL = 32_464

# Table 2 [PDF-CHECKED]: per file, the printed record count and class counts. Names are mapped to
# the loader's canonical names (Table 2 spells "Infiltration" and "DDOS attack-LOIC-UDP"; Table 3 and
# the loader say "Infilteration" and "DoS attacks-LOIC-UDP"). "Label" is the stray header line.
LABEL_ARTIFACT = "Label"
_T2_NAME = {"Infiltration": "Infilteration", "DDOS attack-LOIC-UDP": "DoS attacks-LOIC-UDP"}
_TABLE2_RAW: tuple[tuple[str, int, dict[str, int]], ...] = (
    (
        "02-14-2018",
        1_048_575,
        {"Benign": 667_626, "FTP-BruteForce": 193_360, "SSH-Bruteforce": 187_589},
    ),
    (
        "02-15-2018",
        1_048_575,
        {"Benign": 996_077, "DoS attacks-GoldenEye": 41_508, "DoS attacks-Slowloris": 10_990},
    ),
    (
        "02-16-2018",
        1_048_575,
        {
            "Benign": 446_772,
            "DoS attacks-Hulk": 461_912,
            "DoS attacks-SlowHTTPTest": 139_890,
            LABEL_ARTIFACT: 1,
        },
    ),
    ("02-20-2018", 7_948_748, {"Benign": 7_372_557, "DDoS attacks-LOIC-HTTP": 576_191}),
    (
        "02-21-2018",
        1_048_575,
        {"Benign": 360_833, "DDOS attack-HOIC": 686_012, "DDOS attack-LOIC-UDP": 1_730},
    ),
    (
        "02-22-2018",
        1_048_575,
        {"Benign": 1_048_213, "Brute Force-Web": 249, "Brute Force-XSS": 79, "SQL Injection": 34},
    ),
    (
        "02-23-2018",
        1_048_575,
        {"Benign": 1_048_009, "Brute Force-Web": 362, "Brute Force-XSS": 151, "SQL Injection": 53},
    ),
    (
        "02-28-2018",
        613_104,
        {"Benign": 544_200, "Infiltration": 68_871, LABEL_ARTIFACT: 33},
    ),
    (
        "03-01-2018",
        331_125,
        {"Benign": 238_037, "Infiltration": 93_063, LABEL_ARTIFACT: 25},
    ),
    ("03-02-2018", 1_048_575, {"Benign": 762_384, "Bot": 286_191}),
)
TABLE2: dict[str, dict[str, int]] = {
    stem: {_T2_NAME.get(k, k): v for k, v in cells.items()}
    for stem, (_, _, cells) in zip(c.STEMS, _TABLE2_RAW, strict=True)
}
TABLE2_RECORDS: dict[str, int] = {
    stem: rec for stem, (_, rec, _) in zip(c.STEMS, _TABLE2_RAW, strict=True)
}
TABLE2_DAY: dict[str, str] = {
    stem: day for stem, (day, _, _) in zip(c.STEMS, _TABLE2_RAW, strict=True)
}
TABLE2_SUM = 16_233_002  # sum of the Table 2 record counts
TEXT_TOTAL = 16_228_322  # the total stated in the paper's text
# Other per-class totals recorded in the docs (docs/PAPER_NOTES.md section 3; derived from Table 2)
DOC_TOTALS: dict[str, int] = {"Brute Force-XSS": 230, "SQL Injection": 87}
DOC_ALL_CLASSES_TOTAL = 16_232_943

Cells = dict[str, dict[str, int]]  # file stem -> category -> count


def check_constants() -> None:
    """The transcribed paper tables must add up (script failure otherwise)."""
    if sum(T_C.values()) != T_TOTAL:
        raise RuntimeError("Table 3 counts do not sum to 32,464")
    if set(T_C) - set(c.CATEGORIES):
        raise RuntimeError("a Table 3 class is not a canonical category of the loader")
    for stem, cells in TABLE2.items():
        if sum(cells.values()) != TABLE2_RECORDS[stem]:
            raise RuntimeError(f"Table 2 classes of {stem} do not sum to its record count")
        if set(cells) - set(c.CATEGORIES) - {LABEL_ARTIFACT}:
            raise RuntimeError(f"Table 2 class of {stem} is not a canonical category")
    if sum(TABLE2_RECORDS.values()) != TABLE2_SUM:
        raise RuntimeError("Table 2 record counts do not sum to 16,233,002")
    classes = global_counts(
        {s: {k: v for k, v in cells.items() if k != LABEL_ARTIFACT} for s, cells in TABLE2.items()}
    )
    if sum(classes.values()) != DOC_ALL_CLASSES_TOTAL:
        raise RuntimeError("Table 2 class cells (without Label) do not sum to 16,232,943")
    if any(classes[k] != v for k, v in DOC_TOTALS.items()):
        raise RuntimeError("Table 2 does not give the docs' XSS / SQL totals")


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def verify_files(base: Path) -> tuple[str, dict[str, str]]:
    """SHA-256 of the ten CSVs against the provenance record; returns (manifest hash, hashes)."""
    record = json.loads(PROVENANCE.read_text())
    expected = {x["name"]: x["sha256"] for x in record["accepted_set"]["files"]}
    hashes: dict[str, str] = {}
    for name in c.FILES:
        path = base / name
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
    """What D0-D2 need from S0: counts only (no feature matrix is ever held)."""

    rows: dict[str, int]  # data rows per file (header lines excluded)
    artifacts: dict[str, int]  # repeated header lines per file
    by_type: Cells = field(default_factory=dict)  # file -> raw attack_type -> n
    by_cat: Cells = field(default_factory=dict)  # file -> canonical category -> n


def scan_chunks(chunks: Iterable[tuple[str, pd.DataFrame]], stats: c.StreamStats) -> Scan:
    """Count classes over (stem, chunk) pairs carrying attack_type and attack_category."""
    by_type: Cells = {}
    by_cat: Cells = {}
    for stem, chunk in chunks:
        for col, out in ((c.ATTACK_TYPE_COLUMN, by_type), (c.CATEGORY_COLUMN, by_cat)):
            per = out.setdefault(stem, {})
            for key, n in chunk[col].value_counts().items():
                if n:
                    per[str(key)] = per.get(str(key), 0) + int(n)
    for stem in stats.rows:  # a file with no rows still has (empty) cells
        by_type.setdefault(stem, {})
        by_cat.setdefault(stem, {})
    return Scan(dict(stats.rows), dict(stats.header_artifacts), by_type, by_cat)


def scan_real(config: DatasetConfig, chunk_rows: int) -> Scan:
    stats = c.StreamStats()
    cols = [c.ATTACK_TYPE_COLUMN, c.CATEGORY_COLUMN]
    scan = scan_chunks(c.iter_source_chunks(config, chunk_rows, columns=cols, stats=stats), stats)
    if set(scan.rows) != set(c.STEMS):
        raise RuntimeError("the label pass did not reach every file")
    return scan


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


def _cell(file: str, category: str, paper: int, measured: int) -> dict[str, Any]:
    return {
        "file": file,
        "category": category,
        "table2": paper,
        "measured": measured,
        "equal": paper == measured,
    }


def d0(scan: Scan) -> dict[str, Any]:
    glob = global_counts(scan.by_cat)
    data_rows = sum(scan.rows.values())
    artifacts = sum(scan.artifacts.values())
    cells: list[dict[str, Any]] = []
    for stem in c.STEMS:
        classes = {k for k in TABLE2[stem] if k != LABEL_ARTIFACT} | set(scan.by_cat.get(stem, {}))
        for cat in sorted(classes):
            cells.append(_cell(stem, cat, TABLE2[stem].get(cat, 0), scan.by_cat[stem].get(cat, 0)))
    label_cells = [
        _cell(stem, LABEL_ARTIFACT, TABLE2[stem].get(LABEL_ARTIFACT, 0), scan.artifacts[stem])
        for stem in c.STEMS
        if LABEL_ARTIFACT in TABLE2[stem] or scan.artifacts[stem]
    ]
    file_rows = [
        {
            "file": stem,
            "table2_records": TABLE2_RECORDS[stem],
            "data_rows": scan.rows[stem],
            "header_lines": scan.artifacts[stem],
            "data_rows_equal_records": scan.rows[stem] == TABLE2_RECORDS[stem],
            "data_rows_plus_header_lines_equal_records": scan.rows[stem] + scan.artifacts[stem]
            == TABLE2_RECORDS[stem],
        }
        for stem in c.STEMS
    ]
    table2_class_sums = global_counts(
        {
            s: {k: v for k, v in cells_.items() if k != LABEL_ARTIFACT}
            for s, cells_ in TABLE2.items()
        }
    )
    class_totals = [
        {
            "category": cat,
            "measured": glob.get(cat, 0),
            "table2_sum": table2_class_sums.get(cat, 0),
            "equal_to_table2_sum": glob.get(cat, 0) == table2_class_sums.get(cat, 0),
            "doc_total": DOC_TOTALS.get(cat),
            "equal_to_doc_total": None
            if cat not in DOC_TOTALS
            else glob.get(cat, 0) == DOC_TOTALS[cat],
        }
        for cat in sorted(set(glob) | set(table2_class_sums))
    ]
    absorption: list[dict[str, Any]] = []
    for stem in c.STEMS:
        a = scan.artifacts[stem]
        if not a:
            continue
        absorbing = [
            cat
            for cat in sorted(set(TABLE2[stem]) - {LABEL_ARTIFACT})
            if TABLE2[stem].get(cat, 0) - scan.by_cat[stem].get(cat, 0) == a
        ]
        absorption.append(
            {
                "file": stem,
                "header_lines": a,
                "table2_label_cell": TABLE2[stem].get(LABEL_ARTIFACT, 0),
                "label_cell_equals_header_lines": TABLE2[stem].get(LABEL_ARTIFACT, 0) == a,
                "classes_whose_table2_count_exceeds_measured_by_exactly_that": absorbing,
            }
        )
    all_cells = cells + label_cells
    return {
        "per_file_by_category": scan.by_cat,
        "per_file_by_attack_type": scan.by_type,
        "global_by_category": glob,
        "global_by_attack_type": global_counts(scan.by_type),
        "file_rows": file_rows,
        "header_lines_per_file": scan.artifacts,
        "header_lines_total": artifacts,
        "data_rows_total": data_rows,
        "records_total_incl_header_lines": data_rows + artifacts,
        "totals_vs_paper": {
            "table2_sum": TABLE2_SUM,
            "text_total": TEXT_TOTAL,
            "data_rows_minus_table2_sum": data_rows - TABLE2_SUM,
            "records_minus_table2_sum": data_rows + artifacts - TABLE2_SUM,
            "data_rows_minus_text_total": data_rows - TEXT_TOTAL,
            "doc_all_classes_total": DOC_ALL_CLASSES_TOTAL,
            "data_rows_equal_doc_all_classes_total": data_rows == DOC_ALL_CLASSES_TOTAL,
        },
        "cells": cells,
        "label_cells": label_cells,
        "cells_equal": sum(1 for x in all_cells if x["equal"]),
        "cells_total": len(all_cells),
        "class_totals": class_totals,
        "artifact_absorption": absorption,
    }


def ties(by_cat: Cells, frac: float = F_FIXED) -> list[dict[str, Any]]:
    """Cells whose frac * n is exactly k + 1/2, with what each rounding gives (they differ iff k is even)."""
    out: list[dict[str, Any]] = []
    cells = [(f, cat, n) for f, per in by_cat.items() for cat, n in per.items()]
    cells += [("(global)", cat, n) for cat, n in global_counts(by_cat).items()]
    for f, cat, n in cells:
        if (Decimal(repr(float(frac))) * n) % 1 == Decimal("0.5"):
            up, even = round_count(frac, n, "half_up"), round_count(frac, n, "half_even")
            out.append(
                {
                    "file": f,
                    "category": cat,
                    "n": n,
                    "half_up": up,
                    "half_even": even,
                    "roundings_differ": up != even,
                }
            )
    return out


def artifact_pseudo_class() -> dict[str, Any]:
    """The header lines as a class: 1, 25, 33 and 59 rows must round to 0 under every rule."""
    got = {
        r: {n: round_count(F_FIXED, n, r) for n in ARTIFACT_PSEUDO_CLASS_SIZES}  # type: ignore[arg-type]
        for r in ROUNDINGS
    }
    return {
        "sizes": list(ARTIFACT_PSEUDO_CLASS_SIZES),
        "rounded": got,
        "all_zero": all(v == 0 for r in got.values() for v in r.values()),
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
                "classes_differing": len(d),
                "abs_diff_sum": sum(abs(v) for v in d.values()),
                "verdict": "NOT-EXACT" if d else "EXACT",
            }
    exact = [k for k, v in rules.items() if v["verdict"] == "EXACT"]
    scopes_exact = {k.split("/")[0] for k in exact}
    outcome = (
        "both" if scopes_exact == set(SCOPES) else
        "global only" if scopes_exact == {"global"} else
        "per-file only" if scopes_exact == {"per-file"} else
        "neither"
    )  # fmt: skip
    closest = sorted(
        rules.items(), key=lambda kv: (kv[1]["classes_differing"], kv[1]["abs_diff_sum"], kv[0])
    )
    return {
        "f": F_FIXED,
        "rules": rules,
        "exact_rules": exact,
        "outcome": outcome,
        "scopes_discriminated": outcome in ("global only", "per-file only"),
        "roundings_coincide": {
            s: rules[f"{s}/half_up"]["counts"] == rules[f"{s}/half_even"]["counts"] for s in SCOPES
        },
        "scopes_coincide": {
            r: rules[f"global/{r}"]["counts"] == rules[f"per-file/{r}"]["counts"] for r in ROUNDINGS
        },
        "ties": ties(by_cat),
        "artifact_pseudo_class": artifact_pseudo_class(),
        "closest_misses": [{"rule": k, "diff": v["diff"]} for k, v in closest] if not exact else [],
    }


def d1_ref() -> dict[str, Any]:
    """D1 applied to Table 2's own per-file cells (information; not the verdict)."""
    cells = {s: {k: v for k, v in x.items() if k != LABEL_ARTIFACT} for s, x in TABLE2.items()}
    r = d1(cells)
    return {
        "exact_rules": r["exact_rules"],
        "outcome": r["outcome"],
        "diffs": {k: v["diff"] for k, v in r["rules"].items()},
        "ties": r["ties"],
    }


def intervals(ks: list[int]) -> list[list[float]]:
    out: list[list[int]] = []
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
        "scope_0.002_is_the_only_exact_f": only,
    }


# ----------------------------------------------------------------------------------------- D3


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


def _gap(value: float, window: tuple[int, int]) -> float:
    lo, hi = window
    return 0 if lo <= value <= hi else min(abs(value - lo), abs(value - hi))


def clean_sample(frame: pd.DataFrame, feature_cols: list[str]) -> dict[str, Any]:
    """Drop NaN / +-inf rows, then exact duplicates over features + label (first kept)."""
    feat = frame[feature_cols].to_numpy(dtype=np.float64)
    finite = np.isfinite(feat).all(axis=1)
    label = frame[c.LABEL_COLUMN].to_numpy()
    kept_idx = np.flatnonzero(finite)
    digests = row_digests(feat[finite], label[finite])
    first = ~pd.Series(digests, dtype=object).duplicated().to_numpy()
    kept = frame.iloc[kept_idx[first]]
    n = len(kept)
    benign = int((kept[c.CATEGORY_COLUMN].astype(str) == BENIGN).sum())
    attack = n - benign
    share = attack / n if n else float("nan")
    n_s1 = len(frame)
    return {
        "n_s1": n_s1,
        "attack_share_s1": float(frame[c.LABEL_COLUMN].mean()) if n_s1 else float("nan"),
        "dropped_nan_inf": int((~finite).sum()),
        "duplicates_removed": int(finite.sum() - first.sum()),
        "n": n,
        "benign": benign,
        "attack": attack,
        "attack_share": share,
        "two_x_benign": 2 * benign,
        "gap_benign_vs_fig7": benign - FIG7_BENIGN,
        "gap_attack_vs_fig7": attack - FIG7_ATTACK,
        "gap_n_vs_f4": _gap(n, TARGET_N),
        "gap_two_x_benign_vs_f4": _gap(2 * benign, TARGET_N),
        "gap_share_vs_f4": share - float(TARGET_SHARE),
    }


def _range(rows: list[dict[str, Any]], key: str) -> dict[str, float]:
    vals = [r[key] for r in rows]
    return {"min": min(vals), "max": max(vals), "mean": sum(vals) / len(vals)}


def summarise(per_seed: list[dict[str, Any]]) -> dict[str, Any]:
    keys = (
        "n_s1", "attack_share_s1", "dropped_nan_inf", "duplicates_removed", "n", "benign",
        "attack", "attack_share", "two_x_benign", "gap_benign_vs_fig7", "gap_attack_vs_fig7",
        "gap_n_vs_f4", "gap_two_x_benign_vs_f4", "gap_share_vs_f4",
    )  # fmt: skip
    return {k: _range(per_seed, k) for k in keys}


def d3(
    config: DatasetConfig,
    scan: Scan,
    exact_rules: list[str],
    chunk_rows: int,
    seeds: Sequence[int] | None = None,
) -> dict[str, Any]:
    seeds = list(SEEDS if seeds is None else seeds)
    rules = exact_rules or ["per-file/half_up"]
    feature_cols = list(c.read_schema(config.raw_dir).features)
    groups: dict[str, list[str]] = {}
    counts_of: dict[str, dict[str, int]] = {}
    for r in rules:
        scope, rounding = r.split("/")
        counts = rule_counts(scan.by_cat, scope, rounding, F_FIXED)
        key = json.dumps(counts, sort_keys=True)
        groups.setdefault(key, []).append(r)
        counts_of[key] = counts
    out: dict[str, Any] = {
        "seeds": seeds,
        "targets": {
            "fig7_benign": FIG7_BENIGN,
            "fig7_attack": FIG7_ATTACK,
            "f4_n": list(TARGET_N),
            "f4_share": float(TARGET_SHARE),
        },
        "pipelines": [],
    }
    source = c.chunk_source(config, chunk_rows)
    for key, names in groups.items():
        scope, rounding = names[0].split("/")
        samples = sample_streaming_seeds(
            source,
            c.CATEGORY_COLUMN,
            F_FIXED,
            seeds,
            per_file=scope == "per-file",
            rounding=rounding,  # type: ignore[arg-type]
        )
        per_seed = []
        for seed in seeds:
            row = clean_sample(samples[seed].frame, feature_cols)
            row["seed"] = seed
            per_seed.append(row)
        out["pipelines"].append(
            {
                "rules": names,
                "sampled_counts_s1": counts_of[key],
                "per_seed": per_seed,
                "summary": summarise(per_seed),
            }
        )
    return out


# --------------------------------------------------------------------------------- reporting


def report(r0: dict[str, Any], r1: dict[str, Any], r2: dict[str, Any], r3: dict[str, Any]) -> None:
    print(
        f"D0 cells equal to Table 2 (class cells + Label cells): {r0['cells_equal']}/{r0['cells_total']}"
    )
    for cell in r0["cells"] + r0["label_cells"]:
        if not cell["equal"]:
            print(
                f"D0   NOT EQUAL {cell['file']} / {cell['category']}: "
                f"Table 2 {cell['table2']:,} measured {cell['measured']:,}"
            )
    for fr in r0["file_rows"]:
        print(
            f"D0 {fr['file']}: Table 2 records {fr['table2_records']:,}, data rows {fr['data_rows']:,}, "
            f"header lines {fr['header_lines']}, rows == records: {fr['data_rows_equal_records']}, "
            f"rows + header lines == records: {fr['data_rows_plus_header_lines_equal_records']}"
        )
    tv = r0["totals_vs_paper"]
    print(
        f"D0 data rows {r0['data_rows_total']:,}; header lines {r0['header_lines_total']}; "
        f"records {r0['records_total_incl_header_lines']:,}. vs Table 2 sum {tv['table2_sum']:,}: data rows "
        f"{tv['data_rows_minus_table2_sum']:+,}, records {tv['records_minus_table2_sum']:+,}; vs stated total "
        f"{tv['text_total']:,}: data rows {tv['data_rows_minus_text_total']:+,}; data rows == "
        f"{tv['doc_all_classes_total']:,}: {tv['data_rows_equal_doc_all_classes_total']}"
    )
    for ct in r0["class_totals"]:
        print(
            f"D0 class {ct['category']}: measured {ct['measured']:,}, Table 2 sum {ct['table2_sum']:,}, "
            f"equal {ct['equal_to_table2_sum']}, doc total {ct['doc_total']} equal {ct['equal_to_doc_total']}"
        )
    for ab in r0["artifact_absorption"]:
        print(
            f"D0 header lines in {ab['file']}: {ab['header_lines']}; Table 2 Label cell "
            f"{ab['table2_label_cell']} (equal: {ab['label_cell_equals_header_lines']}); classes whose Table 2 "
            f"count exceeds measured by exactly that: "
            f"{ab['classes_whose_table2_count_exceeds_measured_by_exactly_that']}"
        )
    print(f"D0 global by category {r0['global_by_category']}")
    print(f"D0 global by raw attack_type {r0['global_by_attack_type']}")
    for f_stem in c.STEMS:
        print(f"D0 {f_stem}: by category {r0['per_file_by_category'][f_stem]}")
    for name, v in r1["rules"].items():
        print(
            f"D1 {name:18s} {v['verdict']:10s} total={v['total']:,} "
            f"Benign={v['counts'].get(BENIGN, 0):,} diff={v['diff']}"
        )
    ap = r1["artifact_pseudo_class"]
    print(
        f"D1 the {ap['sizes']} header-line pseudo-class rounds to 0 under every rule: {ap['all_zero']} "
        "(so the artifact treatment cannot change D1)"
    )
    print(f"D1 cells on an exact .5 tie: {r1['ties']}")
    print(
        f"D1 roundings coincide per scope: {r1['roundings_coincide']}; scopes coincide per rounding: "
        f"{r1['scopes_coincide']}"
    )
    print(
        f"D1-ref (Table 2's own cells): outcome {r1['ref']['outcome']}, exact {r1['ref']['exact_rules']}"
    )
    print(
        f"D1 VERDICT: EXACT rules = {r1['exact_rules'] if r1['exact_rules'] else 'none'}; outcome: {r1['outcome']}"
    )
    if r1["outcome"] == "both":
        print("D1 NOTE: both scopes are EXACT: the data cannot discriminate the two scopes.")
    if r1["outcome"] == "neither":
        print(f"D1 closest misses (information only): {r1['closest_misses']}")
    for key, v in r2["combinations"].items():
        print(f"D2 {key:18s} f={v['f_intervals']} ({v['grid_points']} grid points)")
    print(
        f"D2 (scope, 0.002) is the only exact f within the scope: {r2['scope_0.002_is_the_only_exact_f']}"
    )
    for p in r3["pipelines"]:
        s = p["summary"]
        print(f"D3 rules {p['rules']}: sampled counts (S1) {p['sampled_counts_s1']}")
        for k in (
            "n_s1",
            "dropped_nan_inf",
            "duplicates_removed",
            "n",
            "benign",
            "attack",
            "two_x_benign",
        ):
            print(
                f"D3  {k}: min {s[k]['min']:,.0f} max {s[k]['max']:,.0f} mean {s[k]['mean']:,.1f}"
            )
        print(
            f"D3  attack share: S1 {s['attack_share_s1']['min']:.4f}-{s['attack_share_s1']['max']:.4f}, "
            f"cleaned {s['attack_share']['min']:.4f}-{s['attack_share']['max']:.4f}"
        )
        print(
            f"D3  gaps (mean): benign vs Fig 7 {s['gap_benign_vs_fig7']['mean']:+,.0f}, attack vs Fig 7 "
            f"{s['gap_attack_vs_fig7']['mean']:+,.0f}; n vs F4 {s['gap_n_vs_f4']['mean']:,.0f}, 2xBenign vs F4 "
            f"{s['gap_two_x_benign_vs_f4']['mean']:,.0f}, share vs F4 {s['gap_share_vs_f4']['mean']:+.4f}"
        )
    print(
        f"D3 targets: Fig 7 about {FIG7_BENIGN:,} Benign / {FIG7_ATTACK:,} attack after cleaning; F4 n in "
        f"{list(TARGET_N)}, prevalence {float(TARGET_SHARE):.5f}. Every gap is UNEXPLAINED and carried to M3 "
        "(hypothesis H-ST: SMOTETomek). No balancing and no dedupe-before-sample were run."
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
    ap.add_argument("--base", default=str(DEFAULT_BASE), help="directory holding the ten CSVs")
    ap.add_argument("--chunk-rows", type=int, default=c.DEFAULT_CHUNK_ROWS)
    ap.add_argument("--write-sidecar", action="store_true")
    args = ap.parse_args()
    base = Path(args.base)
    config = DatasetConfig("cse_cic_ids2018", base, None)
    timings: dict[str, float] = {}
    try:
        t0 = time.time()
        check_constants()
        manifest, hashes = verify_files(base)
        script_sha = sha256_of(Path(__file__).resolve())
        timings["verify_sha256"] = time.time() - t0
        t = time.time()
        scan = scan_real(config, args.chunk_rows)
        timings["d0_label_pass"] = time.time() - t
        r0 = d0(scan)
        r1 = d1(scan.by_cat)
        r1["ref"] = d1_ref()
        r2 = d2(scan.by_cat)
        t = time.time()
        r3 = d3(config, scan, r1["exact_rules"], args.chunk_rows)
        timings["d3_sampling_and_cleaning"] = time.time() - t
        timings["total"] = time.time() - t0
    except (RuntimeError, LoaderError, OSError) as exc:
        print(f"SCRIPT FAILURE: {exc}", file=sys.stderr)
        return 1
    report(r0, r1, r2, r3)
    print(f"timings (s): { {k: round(v, 1) for k, v in timings.items()} }")
    print(f"peak RSS: {machine_info()['peak_rss_bytes'] / 2**30:.2f} GiB")
    if args.write_sidecar:
        run_hash = hashlib.sha256((manifest + script_sha).encode()).hexdigest()
        sidecar = {
            "script": "docs/evidence/data_cse_cic_ids2018.py",
            "script_sha256": script_sha,
            "manifest_sha256": manifest,
            "data_sha256": hashes,
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "machine": machine_info(),
            "chunk_rows": args.chunk_rows,
            "timings_s": timings,
            "utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tags": ["VERIFIED-DATA"],
            "table3": T_C,
            "table2": TABLE2,
            "D0": r0,
            "D1": r1,
            "D2": r2,
            "D3": r3,
        }
        LOGS.mkdir(parents=True, exist_ok=True)
        out = LOGS / f"data_cse_cic_ids2018_{run_hash[:16]}.json"
        out.write_text(json.dumps(sidecar, indent=2, sort_keys=True) + "\n")
        print(f"sidecar: {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    else:
        print("sidecar: not written (read-only run; pass --write-sidecar)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
