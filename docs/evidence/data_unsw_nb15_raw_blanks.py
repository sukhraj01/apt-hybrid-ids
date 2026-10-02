#!/usr/bin/env python3
"""UNSW-NB15 raw-blank addendum: R0 census, R1 Table 6 check, R2 F4 check under two blank policies.
PRE-REGISTERED, written before this script was run (session 2026-10-02-18). The criteria below are
fixed by the planner; a NOT-EXACT outcome in every cell is a finished, successful (negative) result.
No policies, keys, rules or ranges may be added after the first real per-class count is seen.

Question (Q9). M2b (docs/evidence/data_unsw_nb15.py, FROZEN, DEV-10 Am. 3 / DEV-19) found that Table 6
(80,960 rows: Generic 39,496; Normal 19,488; Exploits 16,187; DoS 1,791; Fuzzers 1,731;
Reconnaissance 1,703; Analysis 564) is not reproduced by any rule of its family on the partition files
or on the raw set (candidate C4) under the NaN-drop rule, which removes 1,452,842 of 2,540,044 raw rows
because 57% of rows have a blank in ct_flw_http_mthd, ct_ftp_cmd or is_ftp_login. This script tests
whether a different blank policy on C4 explains Table 6.

Reuse, not redefinition. Table 6, CAT7, the category index, the F4 window, group_ids and
first_occurrence are IMPORTED from the frozen M2b script (docs/evidence/data_unsw_nb15.py); C4 is
apt_ids.data.unsw_nb15.load_raw (four raw files concatenated, 3 boundary repeats removed, 2,540,044
rows, scope = the raw file). Keys are exactly those of the M2b script's build_candidates() for C4
(copied here verbatim in definition, source: data_unsw_nb15.py lines 596-603 and its docstring):
  rfeats = load_raw(...).feature_columns()                (the 47 feature columns)
  K1 = rfeats                       (INCLUDES the six identifier columns srcip, sport, dstip, dsport,
                                     stime, ltime)
  K2 = K1 plus the binary label     (includes the six identifier columns)
  K3 = rfeats minus {srcip, sport, dstip, dsport, stime, ltime}   (EXCLUDES the six identifier columns)
  K4 = K3 plus the binary label     (excludes the six identifier columns)
Dedupe keeps the FIRST occurrence in row order (raw file 1 before 2 ...); key tuples are compared
exactly (no hashing), as in M2b.

CORRECTION TO THE PLANNER'S PROMPT (recorded per owner's reply, session 2026-10-02-18). The prompt named
the keys "K1', K2', K5, K6". K5 and K6 do not exist (not in the M2b script, its session file, DEV-19 or
anywhere in the repository): that was a planner error. The planner's ruling: read it as "K1-K4 under
each blank policy", exactly as defined above. 2 policies x 4 keys = 8 cells.

R0 (census, report only, no pass/fail, runs on the four raw CSVs with the boundary rule applied, read
with the csv module independently of the loader). Per column of the 49: the number of blank / empty /
whitespace-only cells; for numeric columns the number of non-blank tokens that are not numbers (float()
fails) and the number that parse to a non-finite value, plus the distinct such tokens; for the string
columns (srcip, sport, dstip, dsport, proto, state, service) and attack_cat the token classes {blank,
dash "-", decimal, hex 0x.., dotted-quad IPv4, other} and the distinct-token count. For the six
identifier columns also the number of distinct values. Rows affected: per file and overall, rows with
>= 1 blank in each of the three sparse columns, the blank pattern over the three, the rows with a
blank in any other numeric column, and the three-column blank rows by label. The R0 output states which
identifier columns K1/K2 include and K3/K4 exclude (Q7).

Blank policies (exactly two, no others). The "affected columns" are BLANK_COLS = ct_flw_http_mthd,
ct_ftp_cmd, is_ftp_login. A "blank" is a whitespace-only raw cell, which the loader reads as NaN.
  P_fill0: blank -> 0 in BLANK_COLS, then the C4 drop rule of M2b: drop every row with NaN or +-inf in a
           numeric column of rfeats (so +-inf in any column, and NaN in any other column, still drops).
  P_keep:  blanks retained as NaN in BLANK_COLS only; those three columns are EXCLUDED from the drop
           rule entirely; rows are dropped for NaN or +-inf in the other numeric columns only.
Dependence of the keys on the blank handling (explicit): K1-K4 all contain BLANK_COLS. Under P_fill0 a
blank and a literal 0 are the same value in a key tuple; under P_keep a blank (NaN) is a distinct value
from 0, and two NaNs are equal to each other (the M2b group_ids uses use_na_sentinel=False).

The rule of one cell (policy x key) = M2b's pipeline A2(K): apply the policy's drop rule, keep the
CAT7 categories only (Backdoor, Shellcode, Worms are absent from Table 6), then dedupe(K) keeping the
first occurrence. Sampling (family B) is NOT applied: Table 6 is a pre-cleaning count and the raw set
has no fraction that M2b's D1 found useful; this addendum tests the blank policy only. The pre-dedupe
CAT7 counts of each policy are recorded in the sidecar for information (no status).

R1 (verdict per cell). Per-class counts after the rule compared with Table 6: the 7 classes and the
total 80,960. Status EXACT iff all 7 class counts and the total match; otherwise NOT-EXACT with the
maximum absolute class deviation (and the sum of absolute deviations, information). Q9 is resolved by
the R1 table: the policy of any EXACT cell "matches", otherwise "none".

R2 (report only). Per cell: the total n and the attack share (mean of the binary label over the cell's
rows) compared with the F4 target window n in [42,601, 42,603] (the balanced final n) and the UNSW
share 7,090 / 12,781 = .5547 +- .01; the n-in-window and share-in-tolerance flags are reported
separately.

The rule family is closed at those 2 policies x 4 keys = 8 cells. A negative result is reported as
negative; follow-up ideas become open questions, not extra runs.

Fixed output: the R0 census, the 8-row R1 table, the 8-row R2 table, and (with --write-sidecar only;
read-only otherwise) results/logs/data_unsw_nb15_raw_blanks_<first 16 hex of
sha256(manifest_sha256 + script_sha256)>.json. manifest_sha256 = sha256 of the sorted "name:sha256"
lines of the five files read (UNSW-NB15_1..4.csv, NUSW-NB15_features.csv), each checked against
docs/evidence/provenance/unsw_nb15.json (a mismatch is a script failure, exit 1). The sidecar also
records the script's SHA-256, the frozen M2b script's SHA-256, versions, the machine and every number.
Exit 0 whatever the verdicts; exit 1 only if the script itself fails. Tag: [VERIFIED-DATA] for what it
measures.

Run: .venv/bin/python docs/evidence/data_unsw_nb15_raw_blanks.py [--base DIR] [--write-sidecar]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import re
import sys
import traceback
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))

# The frozen M2b script: Table 6, CAT7, the category index, the F4 window, group_ids and
# first_occurrence are used exactly as defined there (never redefined here).
import data_unsw_nb15 as m2b  # noqa: E402

from apt_ids.data import unsw_nb15 as u  # noqa: E402

PROVENANCE = m2b.PROVENANCE
LOGS = m2b.LOGS
BLANK_COLS: tuple[str, ...] = ("ct_flw_http_mthd", "ct_ftp_cmd", "is_ftp_login")
POLICIES: tuple[str, ...] = ("P_fill0", "P_keep")
KEYS: tuple[str, ...] = ("K1", "K2", "K3", "K4")
# Same as apt_ids.data.unsw_nb15._STR_COLUMNS (private there); attack_cat is handled separately.
STR_COLS: tuple[str, ...] = ("srcip", "sport", "dstip", "dsport", "proto", "state", "service")
IDENT_DISTINCT = u.IDENTIFIER_COLUMNS
_IPV4 = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")
_DECIMAL = re.compile(r"^\d+$")
_HEX = re.compile(r"^0[xX][0-9a-fA-F]+$")
MAX_TOKENS_LISTED = 60


# ---- file verification ------------------------------------------------------------------------


def verify_files(base: Path) -> tuple[str, dict[str, str]]:
    """SHA-256 of the five files read, checked against the provenance record."""
    prov = json.loads(PROVENANCE.read_text())
    recorded = {f["name"]: f["sha256"] for f in prov["accepted_set"]["files"]}
    hashes: dict[str, str] = {}
    for n in (*u.RAW_FILES, u.FEATURES_FILE):
        p = base / n
        if not p.is_file():
            raise RuntimeError(f"missing data file {p}")
        hashes[n] = m2b.sha256_of(p)
        if hashes[n] != recorded[n]:
            raise RuntimeError(f"{n}: sha256 {hashes[n]} differs from the provenance record")
    manifest = "\n".join(f"{n}:{hashes[n]}" for n in sorted(hashes))
    return hashlib.sha256(manifest.encode()).hexdigest(), hashes


# ---- R0 census --------------------------------------------------------------------------------


def token_class(tok: str) -> str:
    s = tok.strip()
    if s == "":
        return "blank"
    if s == "-":
        return "dash"
    if _DECIMAL.match(s):
        return "decimal"
    if _HEX.match(s):
        return "hex"
    if _IPV4.match(s):
        return "ipv4"
    return "other"


def census(base: Path) -> dict[str, Any]:
    """R0: per-column blank / non-numeric census of the four raw CSVs (boundary rule applied)."""
    names = u.read_features_names(base / u.FEATURES_FILE)
    paths = [base / f for f in u.RAW_FILES]
    skip = [False] + [
        u._first_line(b) == u._last_line(a) for a, b in zip(paths, paths[1:], strict=False)
    ]
    idx = {n: i for i, n in enumerate(names)}
    numeric = [n for n in names if n not in STR_COLS and n != "attack_cat"]
    blanks = Counter[str]()
    nonnum: dict[str, Counter[str]] = {n: Counter() for n in numeric}
    nonfinite: dict[str, Counter[str]] = {n: Counter() for n in numeric}
    classes: dict[str, Counter[str]] = {n: Counter() for n in (*STR_COLS, "attack_cat")}
    tokens: dict[str, Counter[str]] = {n: Counter() for n in ("proto", "state", "service")}
    distinct: dict[str, set[str]] = {n: set() for n in IDENT_DISTINCT}
    bi = [idx[c] for c in BLANK_COLS]
    num_idx = [(n, idx[n]) for n in numeric]
    li = idx["label"]
    per_file: dict[str, dict[str, Any]] = {}
    patterns: Counter[tuple[bool, ...]] = Counter()
    blank3_by_label: Counter[str] = Counter()
    other_numeric_blank_rows = 0
    rows_total = 0
    for k, path in enumerate(paths):
        fb = {c: 0 for c in BLANK_COLS}
        any3 = rows = 0
        with path.open(encoding="utf-8-sig", newline="") as fh:
            for r, row in enumerate(csv.reader(fh)):
                if r == 0 and skip[k]:
                    continue
                rows += 1
                pat = tuple(row[i].strip() == "" for i in bi)
                patterns[pat] += 1
                for c, b in zip(BLANK_COLS, pat, strict=True):
                    fb[c] += b
                if any(pat):
                    any3 += 1
                    blank3_by_label[row[li].strip()] += 1
                other_blank = False
                for n, i in num_idx:
                    tok = row[i]
                    s = tok.strip()
                    if s == "":
                        blanks[n] += 1
                        other_blank |= n not in BLANK_COLS
                        continue
                    try:
                        v = float(s)
                    except ValueError:
                        nonnum[n][s] += 1
                        continue
                    if v != v or v in (float("inf"), float("-inf")):
                        nonfinite[n][s] += 1
                other_numeric_blank_rows += other_blank
                for n in (*STR_COLS, "attack_cat"):
                    tok = row[idx[n]]
                    cl = token_class(tok)
                    classes[n][cl] += 1
                    if cl == "blank":
                        blanks[n] += 1
                    if n in tokens:
                        tokens[n][tok.strip()] += 1
                    if n in distinct:
                        distinct[n].add(tok.strip())
                for n in ("stime", "ltime"):
                    distinct[n].add(row[idx[n]].strip())
        per_file[path.stem] = {"rows": rows, "rows_with_blank_in_BLANK_COLS": any3, "blank": fb}
        rows_total += rows
    cols: dict[str, Any] = {}
    for n in names:
        c: dict[str, Any] = {
            "type": "numeric"
            if n in numeric
            else ("attack_cat" if n == "attack_cat" else "string"),
            "blank_cells": int(blanks[n]),
        }
        if n in numeric:
            c["non_numeric_tokens"] = {
                "cells": int(sum(nonnum[n].values())),
                "distinct": dict(nonnum[n].most_common(MAX_TOKENS_LISTED)),
            }
            c["non_finite_tokens"] = {
                "cells": int(sum(nonfinite[n].values())),
                "distinct": dict(nonfinite[n]),
            }
        else:
            c["token_classes"] = dict(classes[n])
        if n in tokens:
            c["distinct_tokens"] = len(tokens[n])
            if len(tokens[n]) <= MAX_TOKENS_LISTED:
                c["tokens"] = dict(tokens[n].most_common())
        if n in distinct:
            c["distinct_values"] = len(distinct[n])
        cols[n] = c
    affected = {n: cols[n]["blank_cells"] for n in names if cols[n]["blank_cells"]}
    return {
        "rows": rows_total,
        "boundary_dropped": int(sum(skip)),
        "columns": cols,
        "columns_with_blanks": affected,
        "per_file": per_file,
        "blank_pattern_over_BLANK_COLS": {
            "|".join(c if b else "-" for c, b in zip(BLANK_COLS, p, strict=True)): int(v)
            for p, v in sorted(patterns.items())
        },
        "rows_with_blank_in_any_BLANK_COL": int(sum(v for p, v in patterns.items() if any(p))),
        "rows_with_blank_in_another_numeric_column": int(other_numeric_blank_rows),
        "blank_BLANK_COLS_rows_by_label": dict(blank3_by_label),
    }


# ---- policies and the rule of one cell --------------------------------------------------------


def apply_policy(frame: pd.DataFrame, feats: list[str], policy: str) -> np.ndarray:
    """Apply a blank policy IN PLACE (P_fill0 fills BLANK_COLS) and return the drop mask.

    The mask is True for rows the policy's drop rule removes (NaN or +-inf in a numeric column of
    ``feats``; P_keep excludes BLANK_COLS from the rule entirely).
    """
    if policy not in POLICIES:
        raise ValueError(policy)
    bad = np.zeros(len(frame), dtype=bool)
    for c in feats:
        if not pd.api.types.is_numeric_dtype(frame[c]):
            continue
        v = frame[c].to_numpy(dtype="float64")
        if c in BLANK_COLS:
            if policy == "P_keep":
                continue
            v = np.where(np.isnan(v), 0.0, v)
            frame[c] = v
        bad |= ~np.isfinite(v)
    return bad


def key_columns(rfeats: list[str]) -> dict[str, tuple[list[str], bool]]:
    """K1-K4 exactly as the M2b script defines them for C4."""
    k3 = [c for c in rfeats if c not in u.IDENTIFIER_COLUMNS]
    return {"K1": (rfeats, False), "K2": (rfeats, True), "K3": (k3, False), "K4": (k3, True)}


def cat_counts(cat_code: np.ndarray) -> np.ndarray:
    """Counts of the CAT7 categories (in CAT7 order) from category indices."""
    return np.bincount(cat_code, minlength=len(u.CATEGORIES))[m2b.CAT7_IDX]


def run_policy(frame: pd.DataFrame, rfeats: list[str], policy: str) -> dict[str, Any]:
    """The four cells of one policy. Mutates ``frame`` (P_fill0 fills BLANK_COLS)."""
    bad = apply_policy(frame, rfeats, policy)
    cat_code = frame[u.CATEGORY_COLUMN].map(m2b.CAT_INDEX).to_numpy(dtype="int64")
    keep = ~bad & np.isin(cat_code, m2b.CAT7_IDX)
    pre = cat_counts(cat_code[keep])
    sub = frame.loc[keep].reset_index(drop=True)
    sub_cat = cat_code[keep]
    label = sub[u.LABEL_COLUMN].to_numpy(dtype="int64")
    out: dict[str, Any] = {
        "policy": policy,
        "rows_in": len(frame),
        "rows_dropped_by_rule": int(bad.sum()),
        "rows_kept_cat7": int(keep.sum()),
        "pre_dedupe_cat7": {c: int(x) for c, x in zip(m2b.CAT7, pre, strict=True)},
        "cells": {},
    }
    for kname, (cols, with_label) in key_columns(rfeats).items():
        gid = m2b.group_ids(sub, cols, label if with_label else None)
        first = m2b.first_occurrence(gid, np.ones(len(gid), dtype=bool))
        counts = cat_counts(sub_cat[first])
        n = int(counts.sum())
        out["cells"][kname] = cell_record(policy, kname, counts, float(label[first].mean()), n)
    return out


def cell_record(policy: str, key: str, counts: np.ndarray, share: float, n: int) -> dict[str, Any]:
    diff = counts - m2b.T_VEC
    exact = bool((diff == 0).all()) and n == m2b.TABLE6_TOTAL
    return {
        "policy": policy,
        "key": key,
        "counts": {c: int(x) for c, x in zip(m2b.CAT7, counts, strict=True)},
        "total": n,
        "diff": {c: int(d) for c, d in zip(m2b.CAT7, diff, strict=True)},
        "R1_status": "EXACT" if exact else "NOT-EXACT",
        "R1_max_abs_class_deviation": int(np.abs(diff).max()),
        "R1_sum_abs_deviation": int(np.abs(diff).sum()),
        "R2_n": n,
        "R2_n_gap_to_window": 0
        if m2b.D2_N_RANGE[0] <= n <= m2b.D2_N_RANGE[1]
        else min(abs(n - m2b.D2_N_RANGE[0]), abs(n - m2b.D2_N_RANGE[1])),
        "R2_n_in_window": m2b.D2_N_RANGE[0] <= n <= m2b.D2_N_RANGE[1],
        "R2_attack_share": share,
        "R2_share_in_tolerance": abs(share - m2b.D2_SHARE) <= m2b.D2_SHARE_TOL,
    }


# ---- self-check (synthetic, runs before the real data) ----------------------------------------


def self_check() -> None:
    """Policy and key semantics on a tiny synthetic frame; raises on any violation."""
    nan = float("nan")
    f = pd.DataFrame(
        {
            "ct_flw_http_mthd": [nan, 0.0, nan, 1.0],
            "ct_ftp_cmd": [nan, 0.0, nan, 0.0],
            "is_ftp_login": [nan, 0.0, nan, 0.0],
            "dur": [1.0, 1.0, 2.0, nan],
        }
    )
    feats = list(f.columns)
    keep_f = f.copy()
    bad_keep = apply_policy(keep_f, feats, "P_keep")
    assert bad_keep.tolist() == [False, False, False, True], bad_keep
    assert keep_f["ct_ftp_cmd"].isna().sum() == 2
    fill_f = f.copy()
    bad_fill = apply_policy(fill_f, feats, "P_fill0")
    assert bad_fill.tolist() == [False, False, False, True], bad_fill
    assert fill_f["ct_ftp_cmd"].isna().sum() == 0
    keep_ids = m2b.group_ids(keep_f.iloc[:2], feats[:3], None)  # row 0 blank, row 1 literal 0
    fill_ids = m2b.group_ids(fill_f.iloc[:2], feats[:3], None)
    assert keep_ids[0] != keep_ids[1], "P_keep: blank must differ from 0"
    assert fill_ids[0] == fill_ids[1], "P_fill0: blank must equal 0"
    inf_f = pd.DataFrame({"ct_ftp_cmd": [nan, 0.0], "dur": [float("inf"), 1.0]})
    assert apply_policy(inf_f.copy(), list(inf_f.columns), "P_keep").tolist() == [True, False]
    assert apply_policy(inf_f.copy(), list(inf_f.columns), "P_fill0").tolist() == [True, False]
    assert key_columns(["srcip", "dur"])["K3"] == (["dur"], False)
    assert token_class(" ") == "blank" and token_class("0x000b") == "hex"


# ---- main -------------------------------------------------------------------------------------


def print_census(r0: dict[str, Any], rfeats: list[str]) -> None:
    print(f"R0 census: {r0['rows']:,} rows (boundary repeats dropped {r0['boundary_dropped']})")
    print("  columns with blank cells:", r0["columns_with_blanks"])
    print(
        f"  rows with a blank in any of {BLANK_COLS}: {r0['rows_with_blank_in_any_BLANK_COL']:,}; "
        f"with a blank in another numeric column: {r0['rows_with_blank_in_another_numeric_column']:,}"
    )
    print("  blank pattern:", r0["blank_pattern_over_BLANK_COLS"])
    print("  three-column blank rows by label:", r0["blank_BLANK_COLS_rows_by_label"])
    for n in IDENT_DISTINCT:
        c = r0["columns"][n]
        print(
            f"  identifier {n}: distinct {c['distinct_values']:,}, blank {c['blank_cells']}, "
            f"classes {c.get('token_classes', c.get('non_numeric_tokens'))}"
        )
    inc = [c for c in u.IDENTIFIER_COLUMNS if c in rfeats]
    print(f"  K1/K2 include identifier columns {inc}; K3/K4 exclude {list(u.IDENTIFIER_COLUMNS)}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=str(ROOT / "data" / "raw" / "unsw_nb15"))
    ap.add_argument(
        "--write-sidecar",
        action="store_true",
        help="also write the sidecar under results/logs/ (default: read-only)",
    )
    args = ap.parse_args()
    base = Path(args.base).expanduser()

    self_check()
    m2b.check_recalled()
    manifest_sha, hashes = verify_files(base)
    script_sha = m2b.sha256_of(Path(__file__).resolve())
    m2b_sha = m2b.sha256_of(Path(m2b.__file__).resolve())
    print(
        f"UNSW-NB15 raw-blank addendum (R0-R2); manifest {manifest_sha[:16]}, script {script_sha[:16]}"
    )

    print("R0 census (csv module, one pass over the four raw files) ...")
    r0 = census(base)

    print("loading C4 ...")
    ds, boundary = u.load_raw(base)
    rfeats = ds.feature_columns()
    frame = ds.frame
    del ds
    if boundary != m2b.BOUNDARY_EXPECTED or len(frame) != r0["rows"]:
        raise RuntimeError(f"C4 differs from the census: {len(frame)} vs {r0['rows']} rows")
    print_census(r0, rfeats)

    results: dict[str, Any] = {}
    for policy in POLICIES:  # P_keep first: P_fill0 mutates the frame
        print(f"policy {policy} ...")
        results[policy] = run_policy(frame, rfeats, policy)
    cells = [results[p]["cells"][k] for p in POLICIES for k in KEYS]

    print("R1 (Table 6; total 80,960):")
    for c in cells:
        print(
            f"  {c['policy']} x {c['key']}: {c['R1_status']}  max|class dev| "
            f"{c['R1_max_abs_class_deviation']}  total {c['total']:,}  counts "
            + " ".join(f"{k}={v:,}" for k, v in c["counts"].items())
        )
    exact = [c for c in cells if c["R1_status"] == "EXACT"]
    print(
        "Q9 verdict: "
        + (f"policy match in {[(c['policy'], c['key']) for c in exact]}" if exact else "none")
    )
    print(f"R2 (F4: n in {m2b.D2_N_RANGE}, share {m2b.D2_SHARE:.4f} +- {m2b.D2_SHARE_TOL}):")
    for c in cells:
        print(
            f"  {c['policy']} x {c['key']}: n={c['R2_n']:,} (in window {c['R2_n_in_window']}, "
            f"gap {c['R2_n_gap_to_window']:,}) share={c['R2_attack_share']:.4f} "
            f"(in tolerance {c['R2_share_in_tolerance']})"
        )

    sidecar = {
        "script": "docs/evidence/data_unsw_nb15_raw_blanks.py",
        "script_sha256": script_sha,
        "frozen_m2b_script_sha256": m2b_sha,
        "manifest_sha256": manifest_sha,
        "data_sha256": hashes,
        "tag": "[VERIFIED-DATA]",
        "run_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "machine": {"node": platform.node(), "platform": platform.platform()},
        "versions": {
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
        },
        "table6": m2b.TABLE6,
        "blank_cols": list(BLANK_COLS),
        "identifier_columns": list(u.IDENTIFIER_COLUMNS),
        "key_definitions": {
            k: {"columns": cols, "with_label": wl} for k, (cols, wl) in key_columns(rfeats).items()
        },
        "R0": r0,
        "policies": results,
        "R1_exact_cells": [(c["policy"], c["key"]) for c in exact],
        "Q9_verdict": "match" if exact else "none",
    }
    if args.write_sidecar:
        run_hash = hashlib.sha256((manifest_sha + script_sha).encode()).hexdigest()
        out = LOGS / f"data_unsw_nb15_raw_blanks_{run_hash[:16]}.json"
        out.write_text(json.dumps(sidecar, indent=2, sort_keys=True, default=str) + "\n")
        print(f"sidecar: {out.relative_to(ROOT)}")
    else:
        print("sidecar: not written (read-only run; pass --write-sidecar)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001  (a failing script must exit 1 with its traceback)
        traceback.print_exc()
        sys.exit(1)
