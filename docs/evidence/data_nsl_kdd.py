#!/usr/bin/env python3
"""NSL-KDD data checks D0-D3 against the real files. PRE-REGISTERED, written before any class
count was computed from real data (session 2026-10-01-09). The criteria below are fixed; a
REFUTED outcome is a finished, successful result. No variants, no widened ranges, no retuning.

Notation: S0 = KDDTrain+ concatenated with KDDTest+ (plain concatenation, no union);
T_c = paper Table 5 count for category c [PDF-CHECKED]: normal 30,821, DoS 21,354, Probe 5,630,
R2L 1,500, U2R 101. Rounding everywhere is round-half-up on exact decimals
(apt_ids.data.sampling.round_half_up), not Python's round().

D0 (informational, runs first): per-category AND per-label counts of S0, for Train+ and Test+
    separately, compared with the [RECALLED] counts in DEV-16 (Train+ 67,343 / 45,927 / 11,656 /
    995 / 52 for normal/DoS/Probe/R2L/U2R; Test+ 9,711 / 7,458 / 2,421 / 2,754 / 200). Equal /
    not equal per cell. The per-label counts exist so the label -> category mapping can be audited.
D1 (exact): with f = 0.4, does round(f * N_c) equal T_c for ALL five categories (N_c = S0
    counts)? EXACT if yes, otherwise NOT-EXACT with the per-class differences.
D2 (H40): F = { f in [0.30, 0.50], grid step 0.0001 : |round(f * N_c) - T_c| <= 1 for every c }.
    H40 SUPPORTED if 0.4 is in F, otherwise REFUTED. Report F as intervals, plus the f values
    (if any) that give an exact match.
D3 (H-nobalance, Q4, NSL-KDD only): target total n in [57,771, 57,773] (the balanced-n range
    from DEV-16/F4) and attack share (binary label mean) within +-0.01 of 8,031/17,332 = 0.4634.
    Duplicate rule: exact duplicates over all 41 feature columns plus the raw attack-type label
    string (the file's `label` field); the `difficulty` field and the derived category are not
    part of the key; the first occurrence is kept. V1 = dedupe S0, then stratified_sample at
    f = 0.4 by attack_category. V2 = stratified_sample at f = 0.4 by attack_category, then
    dedupe. Seeds 0-19 (V1 sampling counts are seed-independent by construction; all 20 seeds
    are run anyway). A hit is a (variant, seed) whose n and share are both in range. Per
    variant: SUPPORTED if hits >= 10/20; WEAK if 1-9/20; REFUTED if 0/20. Report the n
    distribution and the share for each variant.

Fixed output: one verdict line per criterion, and the sidecar
results/logs/data_nsl_kdd_<first 16 hex of sha256(manifest_sha256 + script_sha256)>.json, where
manifest_sha256 is the one nsl_kdd_integrity.py uses (sha256 of the sorted "relpath:sha256"
lines of the accepted files). The sidecar also records the SHA-256 of the data files, the
script's SHA-256, the Python and pandas versions, the seeds and all D0-D3 numbers.
Exit code 0 whatever the verdicts. Exit 1 only if the script itself fails (a data file differs
from its provenance record, an unknown label, an exception). Tag: [VERIFIED-DATA].

Run: .venv/bin/python docs/evidence/data_nsl_kdd.py
"""

from __future__ import annotations

import hashlib
import json
import platform
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from apt_ids.data import nsl_kdd  # noqa: E402
from apt_ids.data.sampling import round_half_up, stratified_sample  # noqa: E402

PROVENANCE = ROOT / "docs" / "evidence" / "provenance" / "nsl_kdd.json"
LOGS = ROOT / "results" / "logs"

CATS = list(nsl_kdd.CATEGORIES)  # normal, DoS, Probe, R2L, U2R
T_C = {"normal": 30_821, "DoS": 21_354, "Probe": 5_630, "R2L": 1_500, "U2R": 101}  # [PDF-CHECKED]
RECALLED = {  # [RECALLED], DEV-16
    "Train+": {"normal": 67_343, "DoS": 45_927, "Probe": 11_656, "R2L": 995, "U2R": 52},
    "Test+": {"normal": 9_711, "DoS": 7_458, "Probe": 2_421, "R2L": 2_754, "U2R": 200},
}
F_FIXED = 0.4
GRID_LO, GRID_HI, GRID_STEP_DEN = 3000, 5000, 10_000  # f = k / 10000
D3_N_LO, D3_N_HI = 57_771, 57_773
D3_SHARE = 8_031 / 17_332
D3_SHARE_TOL = 0.01
SEEDS = list(range(20))


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def verify_files() -> tuple[str, dict[str, str]]:
    prov = json.loads(PROVENANCE.read_text())
    base = ROOT / prov["accepted_set"]["directory"]
    manifest: list[str] = []
    hashes: dict[str, str] = {}
    for rec in sorted(prov["accepted_set"]["files"], key=lambda r: r["name"]):
        path = base / rec["name"]
        digest = sha256_of(path)
        if digest != rec["sha256"]:
            raise RuntimeError(f"{rec['name']}: sha256 {digest} differs from the provenance record")
        hashes[rec["name"]] = digest
        manifest.append(f"{path.relative_to(ROOT).as_posix()}:{digest}")
    manifest.sort()
    return hashlib.sha256("\n".join(manifest).encode()).hexdigest(), hashes


def intervals(ks: list[int]) -> list[list[float]]:
    out: list[list[float]] = []
    for k in ks:
        if out and k == out[-1][1] + 1:
            out[-1][1] = k
        else:
            out.append([k, k])
    return [[lo / GRID_STEP_DEN, hi / GRID_STEP_DEN] for lo, hi in out]


def d0(raw: dict[str, pd.DataFrame]) -> dict[str, Any]:
    res: dict[str, Any] = {}
    for part, df in raw.items():
        cat = df["label"].map(nsl_kdd.ATTACK_CATEGORY)
        by_cat = {c: int((cat == c).sum()) for c in CATS}
        res[part] = {
            "rows": len(df),
            "per_category": by_cat,
            "recalled": RECALLED[part],
            "equal": {c: by_cat[c] == RECALLED[part][c] for c in CATS},
            "per_label": {k: int(v) for k, v in sorted(df["label"].value_counts().items())},
        }
    return res


def d1(n_c: dict[str, int]) -> dict[str, Any]:
    got = {c: round_half_up(F_FIXED, n_c[c]) for c in CATS}
    diff = {c: got[c] - T_C[c] for c in CATS}
    return {
        "f": F_FIXED,
        "round_f_N": got,
        "T_c": T_C,
        "diff": diff,
        "verdict": "EXACT" if all(d == 0 for d in diff.values()) else "NOT-EXACT",
    }


def d2(n_c: dict[str, int]) -> dict[str, Any]:
    ok: list[int] = []
    exact: list[int] = []
    for k in range(GRID_LO, GRID_HI + 1):
        f = k / GRID_STEP_DEN
        diffs = [round_half_up(f, n_c[c]) - T_C[c] for c in CATS]
        if all(abs(d) <= 1 for d in diffs):
            ok.append(k)
            if all(d == 0 for d in diffs):
                exact.append(k)
    in_f = round(F_FIXED * GRID_STEP_DEN) in set(ok)
    return {
        "F_intervals": intervals(ok),
        "F_grid_points": len(ok),
        "exact_match_f": [k / GRID_STEP_DEN for k in exact],
        "0.4_in_F": in_f,
        "verdict": "SUPPORTED" if in_f else "REFUTED",
    }


def dedupe(df: pd.DataFrame) -> pd.DataFrame:
    key = [*nsl_kdd.FEATURE_NAMES, nsl_kdd.ATTACK_TYPE_COLUMN]
    return df.drop_duplicates(subset=key, keep="first")


def verdict3(hits: int) -> str:
    return "SUPPORTED" if hits >= 10 else ("WEAK" if hits >= 1 else "REFUTED")


def d3(s0: pd.DataFrame) -> dict[str, Any]:
    deduped = dedupe(s0)
    out: dict[str, Any] = {
        "s0_rows": len(s0),
        "s0_rows_after_dedupe": len(deduped),
        "target_n": [D3_N_LO, D3_N_HI],
        "target_share": D3_SHARE,
        "share_tolerance": D3_SHARE_TOL,
        "seeds": SEEDS,
    }
    for name in ("V1", "V2"):
        ns: list[int] = []
        shares: list[float] = []
        for seed in SEEDS:
            if name == "V1":
                sample = stratified_sample(deduped, nsl_kdd.CATEGORY_COLUMN, F_FIXED, seed).frame
            else:
                sample = dedupe(
                    stratified_sample(s0, nsl_kdd.CATEGORY_COLUMN, F_FIXED, seed).frame
                )
            ns.append(len(sample))
            shares.append(float(sample[nsl_kdd.LABEL_COLUMN].mean()))
        hit = [
            D3_N_LO <= n <= D3_N_HI and abs(s - D3_SHARE) <= D3_SHARE_TOL
            for n, s in zip(ns, shares, strict=True)
        ]
        out[name] = {
            "n_per_seed": ns,
            "share_per_seed": shares,
            "n_min": min(ns),
            "n_max": max(ns),
            "n_mean": sum(ns) / len(ns),
            "share_min": min(shares),
            "share_max": max(shares),
            "hits": sum(hit),
            "verdict": verdict3(sum(hit)),
        }
    return out


def main() -> int:
    manifest_sha, hashes = verify_files()
    script_sha = sha256_of(Path(__file__).resolve())
    base = ROOT / "data" / "raw" / "nsl_kdd"
    raw = {
        "Train+": nsl_kdd.read_nsl_kdd_file(base / nsl_kdd.TRAIN_FILE),
        "Test+": nsl_kdd.read_nsl_kdd_file(base / nsl_kdd.TEST_FILE),
    }

    r0 = d0(raw)
    n_c = {c: r0["Train+"]["per_category"][c] + r0["Test+"]["per_category"][c] for c in CATS}
    for part in ("Train+", "Test+"):
        for c in CATS:
            print(
                f"D0 {part:6s} {c:6s} measured={r0[part]['per_category'][c]:>7,} "
                f"recalled={RECALLED[part][c]:>7,} "
                f"{'equal' if r0[part]['equal'][c] else 'NOT equal'}"
            )
    print(f"D0 S0 per-category N_c: {n_c}")

    r1 = d1(n_c)
    print(f"D1 {r1['verdict']}  diff(round(0.4*N_c)-T_c)={r1['diff']}")
    r2 = d2(n_c)
    print(
        f"D2 H40 {r2['verdict']}  F={r2['F_intervals']}  exact_f={r2['exact_match_f']}"
    )
    s0 = pd.concat([raw["Train+"], raw["Test+"]], ignore_index=True).rename(
        columns={"label": nsl_kdd.ATTACK_TYPE_COLUMN}
    )
    s0[nsl_kdd.CATEGORY_COLUMN] = s0[nsl_kdd.ATTACK_TYPE_COLUMN].map(nsl_kdd.ATTACK_CATEGORY)
    s0[nsl_kdd.LABEL_COLUMN] = (s0[nsl_kdd.CATEGORY_COLUMN] != "normal").astype("int64")
    r3 = d3(s0)
    for v in ("V1", "V2"):
        x = r3[v]
        print(
            f"D3 {v} {x['verdict']}  hits={x['hits']}/{len(SEEDS)}  n=[{x['n_min']},{x['n_max']}] "
            f"mean={x['n_mean']:.1f}  share=[{x['share_min']:.4f},{x['share_max']:.4f}]"
        )

    run_hash = hashlib.sha256((manifest_sha + script_sha).encode()).hexdigest()
    sidecar = {
        "script": "docs/evidence/data_nsl_kdd.py",
        "script_sha256": script_sha,
        "manifest_sha256": manifest_sha,
        "data_sha256": hashes,
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "seeds": SEEDS,
        "utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tags": ["VERIFIED-DATA"],
        "D0": r0,
        "S0_per_category": n_c,
        "D1": r1,
        "D2": r2,
        "D3": r3,
    }
    LOGS.mkdir(parents=True, exist_ok=True)
    out = LOGS / f"data_nsl_kdd_{run_hash[:16]}.json"
    out.write_text(json.dumps(sidecar, indent=2, sort_keys=True) + "\n")
    print(f"sidecar: {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
