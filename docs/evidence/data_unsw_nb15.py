#!/usr/bin/env python3
"""UNSW-NB15 Table 6 / H-nobalance checks D0-D2. PRE-REGISTERED, written before this script was run
(session 2026-10-01-13). The criteria below are fixed by the planner; a NOT-FOUND / REFUTED outcome
is a finished, successful result. No variants, no widened ranges, no retuning; follow-up ideas
become open questions, not extra runs.

Notation. T_c = paper Table 6 [PDF-CHECKED] for CAT7 = {Generic 39,496; Normal 19,488; Exploits
16,187; DoS 1,791; Fuzzers 1,731; Reconnaissance 1,703; Analysis 564}, total 80,960 (checked in the
script). Backdoor, Shellcode and Worms are absent from Table 6.

Candidate sets (loader: apt_ids.data.unsw_nb15, S0, never sampled):
  C1 = training-set only              (partition, 175,341 rows)
  C2 = testing-set only               (partition, 82,332 rows)
  C3 = training then testing          (partition, 257,673 rows; scope per-file over the 2 files)
  C4 = four raw files concatenated, boundary repeats removed (2,540,044 rows; scope per-file over
       the 4 files)
Dedupe keys: K1 = feature_columns(); K2 = K1 plus label; for C4 only also K3 = K1 minus the
identifier columns {srcip, sport, dstip, dsport, stime, ltime} and K4 = K3 plus label.
Dedupe keeps the FIRST occurrence in row order (candidate order: training before testing, raw file
1 before 2 ...). All pipelines first drop every row with NaN or +-inf in a numeric column of K1
(count reported per candidate); the dedupe key tuples are compared exactly (no hashing).

D0 (informational, runs first). Per attack_category and per raw attack_type, counts for every source
file and every candidate set (on S0, before the NaN/inf drop); label/category consistency counts
(label 0 with category != Normal, label 1 with category == Normal); per-column NaN/inf counts;
comparison to these [RECALLED] counts, equal / not equal per cell, with the sums verified in the
script: training 175,341 (Normal 56,000, Generic 40,000, Exploits 33,393, Fuzzers 18,184, DoS
12,264, Reconnaissance 10,491, Analysis 2,000, Backdoor 1,746, Shellcode 1,133, Worms 130); testing
82,332 (Normal 37,000, Generic 18,871, Exploits 11,132, Fuzzers 6,062, DoS 4,089, Reconnaissance
3,496, Analysis 677, Backdoor 583, Shellcode 378, Worms 44); raw 2,540,044 (Normal 2,218,761,
Generic 215,481, Exploits 44,525, Fuzzers 24,246, DoS 16,353, Reconnaissance 13,987, Analysis
2,677, Backdoor 2,329, Shellcode 1,511, Worms 174). Raw cells are compared on attack_category
(the spelling variant "Backdoors" counts as Backdoor, DEV-19).

D1 (verdict: does any rule in a fixed family reproduce Table 6 exactly?). A pipeline HITS when all 7
CAT7 counts equal T_c. For each candidate C1-C4 the family is
  A0 = keep CAT7 only;
  A1(K) = dedupe(K) over the whole candidate, then keep CAT7;
  A2(K) = keep CAT7, then dedupe(K), for every key K defined for that candidate;
  B = a uniform fraction f applied per category on top of A0, A1(K) and A2(K), with f = k/10000 for
      k = 100..9900 (f in [0.0100, 0.9900] step 0.0001), rounding in {half_up, half_even} and
      scope in {global: round(f * N_c) over the candidate; per-file: sum over source files of
      round(f * n_{file,c})} (the Q6 rule, apt_ids.data.sampling.round_count; counts are
      deterministic, so they are computed by integer arithmetic on the per-cell counts, and the
      script checks that arithmetic against round_count for every k and every cell size it uses).
  Sample-then-dedupe is NOT tested. For a single-file candidate (C1, C2) the two scopes coincide
  and both are listed. Verdict EXACT-FOUND (every hit listed: candidate, pipeline, key, f,
  rounding, scope; the f values that hit are grouped as k-intervals, f = k/10000) or NOT-FOUND. Also reported, as information only, the closest miss per candidate
  and family (smallest max|diff| then smallest sum|diff|; first in the fixed enumeration order on
  ties). Pre-registered interpretation: a 7-of-7 exact match is accepted as evidence (chance is
  negligible); a closest miss is NOT evidence and only seeds a later, separately pre-registered
  session.

D2 (H-nobalance for UNSW-NB15, Q4). Target: n in [42,601, 42,603] and attack share (mean of the
file's binary label over the pipeline's rows) within +-0.01 of the documented UNSW test prevalence
7,090 / 12,781 = 0.554729 (the hybrid test matrix of Table 10, DEV-14 amendment, ".555"). Pipelines:
for each candidate, A0, A1(K), A2(K) for every defined K; and, if D1 found an exact pipeline Pi*,
Pi* alone and Pi* followed by dedupe(K) (first occurrence, K as above) for every K defined for its
candidate (all f values of one hit group give the same cell counts, hence the same rows for
a seed, so the smallest f represents the group). If Pi* contains sampling (family B) it is run for seeds 0-19 with
apt_ids.data.sampling.stratified_sample and n / share are reported as ranges; such a pipeline is a
hit only if ALL 20 seeds are in range. n and attack share are reported for every pipeline (information);
a hit is a pipeline with both in range. Verdict SUPPORTED if at least one hit, REFUTED if none. If
SUPPORTED, every hit is listed (several hits mean the data cannot tell the rules apart).

Fixed output: one verdict line per criterion, and (with --write-sidecar only; read-only otherwise)
results/logs/data_unsw_nb15_<first 16 hex of sha256(manifest_sha256 + script_sha256)>.json.
manifest_sha256 = sha256 of the sorted "name:sha256" lines of the seven files this script reads
(training-set, testing-set, UNSW-NB15_1..4, NUSW-NB15_features.csv); each is also checked against
docs/evidence/provenance/unsw_nb15.json (a mismatch is a script failure, exit 1). The sidecar records
these hashes, the script's SHA-256, the Python / pandas / numpy versions, the machine, and all
D0-D2 numbers. Exit 0 whatever the verdicts; exit 1 only if the script itself fails. Tag:
[VERIFIED-DATA] for what it measures.

Run: .venv/bin/python docs/evidence/data_unsw_nb15.py [--base DIR] [--write-sidecar]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import traceback
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apt_ids.data import unsw_nb15 as u  # noqa: E402
from apt_ids.data.sampling import round_count, stratified_sample  # noqa: E402
from apt_ids.util.config import DatasetConfig  # noqa: E402

PROVENANCE = ROOT / "docs" / "evidence" / "provenance" / "unsw_nb15.json"
LOGS = ROOT / "results" / "logs"

# [PDF-CHECKED] Table 6 as printed.
TABLE6: dict[str, int] = {
    "Generic": 39_496,
    "Normal": 19_488,
    "Exploits": 16_187,
    "DoS": 1_791,
    "Fuzzers": 1_731,
    "Reconnaissance": 1_703,
    "Analysis": 564,
}
CAT7: tuple[str, ...] = tuple(TABLE6)
TABLE6_TOTAL = 80_960
CAT_INDEX = {c: i for i, c in enumerate(u.CATEGORIES)}
CAT7_IDX = [CAT_INDEX[c] for c in CAT7]
T_VEC = np.array([TABLE6[c] for c in CAT7], dtype=np.int64)
NORMAL_POS7 = CAT7.index("Normal")

# [RECALLED] from the planner's prompt; verified to sum correctly in check_recalled().
RECALLED: dict[str, dict[str, int]] = {
    "training": {
        "Normal": 56_000,
        "Generic": 40_000,
        "Exploits": 33_393,
        "Fuzzers": 18_184,
        "DoS": 12_264,
        "Reconnaissance": 10_491,
        "Analysis": 2_000,
        "Backdoor": 1_746,
        "Shellcode": 1_133,
        "Worms": 130,
    },
    "testing": {
        "Normal": 37_000,
        "Generic": 18_871,
        "Exploits": 11_132,
        "Fuzzers": 6_062,
        "DoS": 4_089,
        "Reconnaissance": 3_496,
        "Analysis": 677,
        "Backdoor": 583,
        "Shellcode": 378,
        "Worms": 44,
    },
    "raw": {
        "Normal": 2_218_761,
        "Generic": 215_481,
        "Exploits": 44_525,
        "Fuzzers": 24_246,
        "DoS": 16_353,
        "Reconnaissance": 13_987,
        "Analysis": 2_677,
        "Backdoor": 2_329,
        "Shellcode": 1_511,
        "Worms": 174,
    },
}
RECALLED_TOTALS = {"training": 175_341, "testing": 82_332, "raw": 2_540_044}

D2_N_RANGE = (42_601, 42_603)
D2_SHARE = 7_090 / 12_781
D2_SHARE_TOL = 0.01
K_GRID = np.arange(100, 9901, dtype=np.int64)  # f = k / 10000
ROUNDINGS = ("half_up", "half_even")
SEEDS = tuple(range(20))
BOUNDARY_EXPECTED = 3


def check_recalled() -> dict[str, bool]:
    """Verify that the recalled per-class counts sum to the recalled totals (and Table 6's sum)."""
    out = {k: sum(v.values()) == RECALLED_TOTALS[k] for k, v in RECALLED.items()}
    out["table6_total"] = sum(TABLE6.values()) == TABLE6_TOTAL
    if not all(out.values()):
        raise RuntimeError(f"recalled counts do not sum to their totals: {out}")
    return out


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def verify_files(base: Path) -> tuple[str, dict[str, str]]:
    """SHA-256 of the seven files read, checked against the provenance record."""
    prov = json.loads(PROVENANCE.read_text())
    recorded = {f["name"]: f["sha256"] for f in prov["accepted_set"]["files"]}
    names = [*u.PARTITION_FILES, *u.RAW_FILES, u.FEATURES_FILE]
    hashes: dict[str, str] = {}
    for n in names:
        p = base / n
        if not p.is_file():
            raise RuntimeError(f"missing data file {p}")
        hashes[n] = sha256_of(p)
        if hashes[n] != recorded[n]:
            raise RuntimeError(f"{n}: sha256 {hashes[n]} differs from the provenance record")
    manifest = "\n".join(f"{n}:{hashes[n]}" for n in sorted(hashes))
    return hashlib.sha256(manifest.encode()).hexdigest(), hashes


# ---- candidate preparation ------------------------------------------------------------------


class Cand:
    """One candidate set reduced to compact arrays (the big frame is dropped after preparation)."""

    def __init__(
        self,
        name: str,
        frame: pd.DataFrame,
        feats: list[str],
        keys: dict[str, tuple[list[str], bool]],
    ):
        self.name = name
        self.files = [str(x) for x in frame[u.SOURCE_FILE_COLUMN].cat.categories]
        self.keys = list(keys)
        self.n_s0 = len(frame)
        self.d0 = describe_s0(frame, self.files)
        numeric = [c for c in feats if pd.api.types.is_numeric_dtype(frame[c])]
        bad = np.zeros(len(frame), dtype=bool)
        naninf: dict[str, dict[str, int]] = {}
        for c in numeric:
            v = frame[c].to_numpy(dtype="float64")
            nan, inf = int(np.isnan(v).sum()), int(np.isinf(v).sum())
            if nan or inf:
                naninf[c] = {"nan": nan, "inf": inf}
            bad |= ~np.isfinite(v)
        self.naninf_by_column = naninf
        self.n_dropped_naninf = int(bad.sum())
        clean = frame.loc[~bad].reset_index(drop=True)
        self.n_clean = len(clean)
        self.file_code = clean[u.SOURCE_FILE_COLUMN].cat.codes.to_numpy().astype(np.int64)
        self.cat_code = clean[u.CATEGORY_COLUMN].map(CAT_INDEX).to_numpy(dtype="int64")
        self.label = clean[u.LABEL_COLUMN].to_numpy(dtype="int64")
        self.cat7 = np.isin(self.cat_code, CAT7_IDX)
        self.gid: dict[str, np.ndarray] = {}
        for kname, (cols, with_label) in keys.items():
            self.gid[kname] = group_ids(clean, cols, self.label if with_label else None)

    # -- pipeline row masks --
    def mask(self, fam: str, key: str | None) -> np.ndarray:
        if fam == "A0":
            return self.cat7.copy()
        gid = self.gid[key or ""]
        if fam == "A1":
            return first_occurrence(gid, np.ones(len(gid), dtype=bool)) & self.cat7
        if fam == "A2":
            return first_occurrence(gid, self.cat7)
        raise ValueError(fam)

    def cells(self, mask: np.ndarray) -> np.ndarray:
        """Counts per (source file, category) of the masked rows, shape (n_files, 10)."""
        idx = self.file_code[mask] * len(u.CATEGORIES) + self.cat_code[mask]
        n = len(self.files) * len(u.CATEGORIES)
        return np.bincount(idx, minlength=n).reshape(len(self.files), len(u.CATEGORIES))


def group_ids(frame: pd.DataFrame, cols: list[str], extra: np.ndarray | None) -> np.ndarray:
    """Exact row-tuple ids: rows share an id iff they agree on every column of ``cols``."""
    gid = np.zeros(len(frame), dtype=np.int64)
    for c in cols:
        codes, uniques = pd.factorize(frame[c], use_na_sentinel=False)
        gid, _ = pd.factorize(gid * max(len(uniques), 1) + codes)
        gid = gid.astype(np.int64)
    if extra is not None:
        gid, _ = pd.factorize(gid * 2 + extra)
        gid = gid.astype(np.int64)
    return gid


def first_occurrence(gid: np.ndarray, subset: np.ndarray) -> np.ndarray:
    """Mask of the first row (in row order) of each id, counting only rows inside ``subset``."""
    out = np.zeros(len(gid), dtype=bool)
    pos = np.flatnonzero(subset)
    keep = ~pd.Series(gid[pos]).duplicated(keep="first").to_numpy()
    out[pos[keep]] = True
    return out


def describe_s0(frame: pd.DataFrame, files: list[str]) -> dict[str, Any]:
    """D0 numbers for one candidate: category / raw attack_type counts and label consistency."""
    cat = frame[u.CATEGORY_COLUMN].astype(str)
    atype = frame[u.ATTACK_TYPE_COLUMN].astype(str)
    src = frame[u.SOURCE_FILE_COLUMN].astype(str)
    label = frame[u.LABEL_COLUMN]
    out: dict[str, Any] = {
        "rows": len(frame),
        "category_counts": cat.value_counts().to_dict(),
        "attack_type_counts": {repr(k): v for k, v in atype.value_counts().to_dict().items()},
        "by_file": {},
        "label0_category_not_normal": int(((label == 0) & (cat != "Normal")).sum()),
        "label1_category_normal": int(((label == 1) & (cat == "Normal")).sum()),
        "attack_share_s0": float(label.mean()),
    }
    for f in files:
        m = src == f
        out["by_file"][f] = {
            "rows": int(m.sum()),
            "category_counts": cat[m].value_counts().to_dict(),
            "attack_type_counts": {
                repr(k): v for k, v in atype[m].value_counts().to_dict().items()
            },
        }
    return out


# ---- D1 arithmetic --------------------------------------------------------------------------


def rounded(kn: np.ndarray, rounding: str) -> np.ndarray:
    """round(k * n / 10000) for integer arrays ``kn = k * n`` (exact integer arithmetic)."""
    q, r = np.divmod(kn, 10_000)
    if rounding == "half_up":
        return q + (r >= 5_000)
    return q + ((r > 5_000) | ((r == 5_000) & (q % 2 == 1)))


def verify_rounding(sizes: set[int]) -> int:
    """Check the integer rounding against round_count (the Q6 rule) for every k and cell size."""
    checked = 0
    for n in sorted(sizes):
        for rounding in ROUNDINGS:
            got = rounded(K_GRID * n, rounding)
            for k, g in zip(K_GRID.tolist(), got.tolist(), strict=True):
                if round_count(k / 10_000, n, rounding) != g:  # type: ignore[arg-type]
                    raise RuntimeError(f"integer rounding != round_count at k={k} n={n} {rounding}")
                checked += 1
    return checked


def b_search(cells7: np.ndarray) -> list[dict[str, Any]]:
    """For one base pipeline (cells shape (n_files, 7)), score every (rounding, scope, k)."""
    out = []
    for rounding in ROUNDINGS:
        per_file = rounded(K_GRID[:, None, None] * cells7[None, :, :], rounding).sum(axis=1)
        global_ = rounded(K_GRID[:, None] * cells7.sum(axis=0)[None, :], rounding)
        for scope, arr in (("global", global_), ("per-file", per_file)):
            diff = arr - T_VEC[None, :]
            mx, sm = np.abs(diff).max(axis=1), np.abs(diff).sum(axis=1)
            best = int(np.lexsort((np.arange(len(K_GRID)), sm, mx))[0])
            out.append(
                {
                    "rounding": rounding,
                    "scope": scope,
                    "hits_k": [int(k) for k in K_GRID[mx == 0]],
                    "best_k": int(K_GRID[best]),
                    "best_max": int(mx[best]),
                    "best_sum": int(sm[best]),
                    "best_diff": {c: int(d) for c, d in zip(CAT7, diff[best], strict=True)},
                }
            )
    return out


def better(new: dict[str, Any], old: dict[str, Any] | None) -> bool:
    return old is None or (new["max_abs"], new["sum_abs"]) < (old["max_abs"], old["sum_abs"])


def pipelines_for(cd: Cand) -> list[tuple[str, str | None]]:
    return [("A0", None)] + [(fam, k) for fam in ("A1", "A2") for k in cd.keys]


def pname(fam: str, key: str | None) -> str:
    return fam if key is None else f"{fam}({key})"


def run_d1(
    cands: dict[str, Cand],
) -> tuple[dict[str, Any], dict[tuple[str, str, str | None], np.ndarray]]:
    hits: list[dict[str, Any]] = []
    closest: dict[str, dict[str, Any]] = {}
    base_cells: dict[tuple[str, str, str | None], np.ndarray] = {}
    sizes: set[int] = set()
    for cname, cd in cands.items():
        for fam, key in pipelines_for(cd):
            cells = cd.cells(cd.mask(fam, key))
            cells7 = cells[:, CAT7_IDX]
            base_cells[(cname, fam, key)] = cells
            sizes |= {int(x) for x in cells7.ravel() if x > 0}
            counts = cells7.sum(axis=0)
            diff = counts - T_VEC
            rec = {
                "candidate": cname,
                "pipeline": pname(fam, key),
                "max_abs": int(np.abs(diff).max()),
                "sum_abs": int(np.abs(diff).sum()),
                "diff": {c: int(d) for c, d in zip(CAT7, diff, strict=True)},
            }
            if rec["max_abs"] == 0:
                hits.append(
                    {**rec, "family": fam, "key": key, "f": None, "rounding": None, "scope": None}
                )
            fkey = f"{cname}/{fam}"
            if better(rec, closest.get(fkey)):
                closest[fkey] = rec
            for res in b_search(cells7):
                brec = {
                    "candidate": cname,
                    "pipeline": f"B on {pname(fam, key)}",
                    "max_abs": res["best_max"],
                    "sum_abs": res["best_sum"],
                    "diff": res["best_diff"],
                    "f": res["best_k"] / 10_000,
                    "rounding": res["rounding"],
                    "scope": res["scope"],
                }
                if res["hits_k"]:
                    # One entry per (candidate, base pipeline, rounding, scope); the f values that
                    # hit are listed as k-intervals (f = k / 10000). All of them give the same cell
                    # counts, hence the same rows for a given seed; D2 uses the smallest f.
                    ks = res["hits_k"]
                    cuts = [i + 1 for i in range(len(ks) - 1) if ks[i + 1] != ks[i] + 1]
                    runs = [(r[0], r[-1]) for r in np.split(np.array(ks), cuts)]
                    hits.append(
                        {
                            "candidate": cname,
                            "pipeline": f"B on {pname(fam, key)}",
                            "family": "B",
                            "base": fam,
                            "key": key,
                            "f": ks[0] / 10_000,
                            "k_intervals": [[int(a), int(b)] for a, b in runs],
                            "n_f": len(ks),
                            "rounding": res["rounding"],
                            "scope": res["scope"],
                            "max_abs": 0,
                            "sum_abs": 0,
                        }
                    )
                bkey = f"{cname}/B"
                if better(brec, closest.get(bkey)):
                    closest[bkey] = brec
    verified = verify_rounding(sizes)
    verdict = "EXACT-FOUND" if hits else "NOT-FOUND"
    return (
        {"verdict": verdict, "hits": hits, "closest": closest, "rounding_checks": verified},
        base_cells,
    )


# ---- D2 -------------------------------------------------------------------------------------


def in_range(n: float, share: float) -> bool:
    return D2_N_RANGE[0] <= n <= D2_N_RANGE[1] and abs(share - D2_SHARE) <= D2_SHARE_TOL


def run_d2(cands: dict[str, Cand], d1: dict[str, Any]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for cname, cd in cands.items():
        for fam, key in pipelines_for(cd):
            mask = cd.mask(fam, key)
            n = int(mask.sum())
            share = float(cd.label[mask].mean()) if n else float("nan")
            rows.append(
                {
                    "candidate": cname,
                    "pipeline": pname(fam, key),
                    "n": n,
                    "share": share,
                    "hit": in_range(n, share),
                }
            )
    # Pi*: every exact D1 pipeline, alone and followed by dedupe(K).
    seen: set[str] = set()
    for h in d1["hits"]:
        cd = cands[h["candidate"]]
        base = h["base"] if h["family"] == "B" else h["family"]
        desc = f"{h['candidate']}:{h['pipeline']}:f={h['f']}:{h['rounding']}:{h['scope']}"
        if desc in seen:
            continue
        seen.add(desc)
        base_mask = cd.mask(base, h["key"])
        if h["family"] != "B":
            variants = {"alone": [base_mask]}
            for k in cd.keys:
                variants[f"then dedupe({k})"] = [base_mask & first_occurrence(cd.gid[k], base_mask)]
        else:
            variants = {"alone": [], **{f"then dedupe({k})": [] for k in cd.keys}}
            pos = np.flatnonzero(base_mask)
            small = pd.DataFrame(
                {
                    "attack_category": [u.CATEGORIES[i] for i in cd.cat_code[pos]],
                    "source_file": [cd.files[i] for i in cd.file_code[pos]],
                    "row": pos,
                }
            )
            for seed in SEEDS:
                s = stratified_sample(
                    small,
                    "attack_category",
                    h["f"],
                    seed,
                    within="source_file" if h["scope"] == "per-file" else None,
                    rounding=h["rounding"],
                )
                m = np.zeros(len(cd.label), dtype=bool)
                m[s.frame["row"].to_numpy()] = True
                variants["alone"].append(m)
                for k in cd.keys:
                    variants[f"then dedupe({k})"].append(m & first_occurrence(cd.gid[k], m))
        for vname, masks in variants.items():
            ns = [int(m.sum()) for m in masks]
            shares = [float(cd.label[m].mean()) for m in masks]
            hit = all(in_range(n, s) for n, s in zip(ns, shares, strict=True))
            rows.append(
                {
                    "candidate": h["candidate"],
                    "pipeline": f"Pi* [{desc}] {vname}",
                    "n": ns[0] if len(set(ns)) == 1 else [min(ns), max(ns)],
                    "share": shares[0] if len(set(shares)) == 1 else [min(shares), max(shares)],
                    "seeds": len(masks),
                    "hit": hit,
                }
            )
    hits = [r for r in rows if r["hit"]]
    return {
        "verdict": "SUPPORTED" if hits else "REFUTED",
        "target_n": list(D2_N_RANGE),
        "target_share": D2_SHARE,
        "share_tolerance": D2_SHARE_TOL,
        "pipelines": rows,
        "hits": hits,
    }


# ---- D0 summary -----------------------------------------------------------------------------


def run_d0(
    cands: dict[str, Cand], boundary_dropped: int, recalled_ok: dict[str, bool]
) -> dict[str, Any]:
    cells: dict[str, dict[str, Any]] = {}
    for label, cname in (("training", "C1"), ("testing", "C2"), ("raw", "C4")):
        measured = {c: int(cands[cname].d0["category_counts"].get(c, 0)) for c in u.CATEGORIES}
        cmp = {
            c: {
                "recalled": RECALLED[label][c],
                "measured": measured[c],
                "equal": RECALLED[label][c] == measured[c],
            }
            for c in u.CATEGORIES
        }
        cells[label] = cmp
    equal = sum(v["equal"] for cmp in cells.values() for v in cmp.values())
    total = sum(len(cmp) for cmp in cells.values())
    return {
        "recalled_sums_ok": recalled_ok,
        "recalled_vs_measured": cells,
        "cells_equal": equal,
        "cells_total": total,
        "boundary_dropped": boundary_dropped,
        "boundary_expected": BOUNDARY_EXPECTED,
        "candidates": {
            n: {
                "s0": c.d0,
                "files": c.files,
                "s0_rows": c.n_s0,
                "naninf_dropped": c.n_dropped_naninf,
                "naninf_by_column": c.naninf_by_column,
                "clean_rows": c.n_clean,
            }
            for n, c in cands.items()
        },
    }


# ---- main -----------------------------------------------------------------------------------


def build_candidates(base: Path) -> tuple[dict[str, Cand], int]:
    """C1-C4 as :class:`Cand` objects, and the number of raw boundary repeats dropped."""
    ds = u.load(DatasetConfig("unsw_nb15", base, None, source="partition"), seed=0)
    feats = ds.feature_columns()
    cands: dict[str, Cand] = {}
    for name, files in (
        ("C1", [u.PARTITION_FILES[0]]),
        ("C2", [u.PARTITION_FILES[1]]),
        ("C3", list(u.PARTITION_FILES)),
    ):
        stems = [Path(f).stem for f in files]
        sub = ds.frame[ds.frame[u.SOURCE_FILE_COLUMN].astype(str).isin(stems)].copy()
        sub[u.SOURCE_FILE_COLUMN] = pd.Categorical(
            sub[u.SOURCE_FILE_COLUMN].astype(str), categories=stems
        )
        cands[name] = Cand(
            name, sub.reset_index(drop=True), feats, {"K1": (feats, False), "K2": (feats, True)}
        )
        print(f"  {name}: {len(sub):,} rows")
    del ds
    raw_ds, boundary = u.load_raw(base)
    rfeats = raw_ds.feature_columns()
    k3 = [c for c in rfeats if c not in u.IDENTIFIER_COLUMNS]
    cands["C4"] = Cand(
        "C4",
        raw_ds.frame,
        rfeats,
        {"K1": (rfeats, False), "K2": (rfeats, True), "K3": (k3, False), "K4": (k3, True)},
    )
    print(f"  C4: {cands['C4'].n_s0:,} rows")
    return cands, boundary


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

    recalled_ok = check_recalled()
    manifest_sha, hashes = verify_files(base)
    script_sha = sha256_of(Path(__file__).resolve())
    print(
        f"UNSW-NB15 D0-D2 (Table 6 / H-nobalance); manifest {manifest_sha[:16]}, script {script_sha[:16]}"
    )

    print("loading candidates ...")
    cands, boundary = build_candidates(base)

    d0 = run_d0(cands, boundary, recalled_ok)
    print(
        f"D0 (informational): {d0['cells_equal']} of {d0['cells_total']} recalled cells equal the data; "
        f"boundary rows dropped {boundary} (expected {BOUNDARY_EXPECTED})"
    )
    for n, c in cands.items():
        print(
            f"  {n}: S0 {c.n_s0:,} rows, NaN/inf-dropped {c.n_dropped_naninf:,}, clean {c.n_clean:,}"
        )

    d1, _ = run_d1(cands)
    print(
        f"D1: {d1['verdict']} ({len(d1['hits'])} hit group(s); integer rounding checked "
        f"{d1['rounding_checks']:,} times against round_count)"
    )
    for h in d1["hits"]:
        where = f"f in k-intervals {h['k_intervals']} /10000" if h.get("k_intervals") else ""
        print(f"  HIT {h['candidate']} {h['pipeline']} {where} {h['rounding']} {h['scope']}")
    for k, v in sorted(d1["closest"].items()):
        print(
            f"  closest {k}: max|diff| {v['max_abs']} sum|diff| {v['sum_abs']} via {v['pipeline']}"
            + (f" f={v['f']} {v['rounding']} {v['scope']}" if v.get("f") else "")
        )

    d2 = run_d2(cands, d1)
    print(
        f"D2: {d2['verdict']} ({len(d2['hits'])} hit(s)); target n {D2_N_RANGE}, share {D2_SHARE:.4f} +- {D2_SHARE_TOL}"
    )
    for r in d2["pipelines"]:
        print(f"  {r['candidate']} {r['pipeline']}: n={r['n']} share={r['share']} hit={r['hit']}")

    sidecar = {
        "script": "docs/evidence/data_unsw_nb15.py",
        "script_sha256": script_sha,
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
        "seeds": list(SEEDS),
        "k_grid": [int(K_GRID[0]), int(K_GRID[-1]), 1],
        "table6": TABLE6,
        "D0": d0,
        "D1": d1,
        "D2": d2,
    }
    if args.write_sidecar:
        run_hash = hashlib.sha256((manifest_sha + script_sha).encode()).hexdigest()
        out = LOGS / f"data_unsw_nb15_{run_hash[:16]}.json"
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
