#!/usr/bin/env python3
"""NSL-KDD per-file sampling check E1-E3. PRE-REGISTERED, written before this script was run
(session 2026-10-01-10). POST-HOC hypothesis: it was derived by hand from the D0 counts after D1
(docs/evidence/data_nsl_kdd.py) came back NOT-EXACT, so it is exploratory until confirmed on
independent data (CIC-IDS2017 per-day files, M2c). The criteria below are fixed; a NOT-EXACT
outcome is a finished, successful result. No variants, no widened ranges.

Hypothesis H40-file: Table 5 = sum over the two files (KDDTrain+, KDDTest+) of
round_half_up(0.4 * n_{file,c}) per category c, i.e. the files were sampled separately,
stratified, and concatenated. T_c = paper Table 5 [PDF-CHECKED]: normal 30,821, DoS 21,354,
Probe 5,630, R2L 1,500, U2R 101. Half-up = floor(f*n + 1/2) on exact arithmetic
(apt_ids.data.sampling.round_half_up).

E1 (verdict): per-file rule, f = 0.4, half-up, per category: sum over files of
    round_half_up(0.4, n_{file,c}) equals T_c for ALL five categories -> EXACT, else NOT-EXACT
    with the per-class differences.
E2 (informational, no verdict): over f = k/10000 in [0.30, 0.50] x rounding {half-up, half-even,
    floor, ceil} x scope {global: round(f * N_c); per-file: sum over files of
    round(f * n_{file,c})}, list every (scope, rounding) combination that matches T_c on all
    five categories, as f intervals. State whether (per-file, half-up, 0.4) is the only exact
    match within scope per-file.
E3 (informational, no verdict): W1 = per-file dedupe (key: 41 features + the raw attack-type label,
    keep first; the same rule as data_nsl_kdd.dedupe), then per-file stratified_sample at 0.4 by
    category, concatenated. W2 = per-file stratified_sample at 0.4 (seeds 0-19), concatenated, then
    dedupe over the concatenation. Report n and attack share (binary label mean) and the residual
    against the target n in [57,771, 57,773] (distance to the nearest bound, 0 inside) and share
    8,031/17,332 = 0.4634. SMOTETomek is NOT run here. The residual is an unexplained gap carried to
    M3 (hypothesis H-ST).

Fixed output: one summary line per criterion, and the sidecar
results/logs/data_nsl_kdd_perfile_<first 16 hex of sha256(manifest_sha256 + script_sha256)>.json.
manifest_sha256 is the one nsl_kdd_integrity.py / data_nsl_kdd.py use. The sidecar records the
SHA-256 of the data files, of this script and of data_nsl_kdd.py (whose helpers are reused), the
Python and pandas versions, the seeds and all E1-E3 numbers. Exit code 0 whatever the verdicts.
Exit 1 only if the script itself fails. Tag: [VERIFIED-DATA] for what it measures.

Run: .venv/bin/python docs/evidence/data_nsl_kdd_perfile.py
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

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))

import data_nsl_kdd as d  # noqa: E402  (reuse: helpers, constants, the dedupe rule)

from apt_ids.data import nsl_kdd  # noqa: E402
from apt_ids.data.sampling import round_half_up, stratified_sample  # noqa: E402

CATS = d.CATS
T_C = d.T_C
F_FIXED = d.F_FIXED
SEEDS = d.SEEDS
DEN = d.GRID_STEP_DEN  # f = k / 10000
ROUNDINGS = ("half-up", "half-even", "floor", "ceil")
SCOPES = ("global", "per-file")
FILES = ("Train+", "Test+")


def rnd(rule: str, k: int, n: int) -> int:
    """Round (k/10000) * n to an integer under ``rule``, in exact integer arithmetic."""
    x = k * n
    q, r = divmod(x, DEN)
    if rule == "floor":
        return q
    if rule == "ceil":
        return q + (1 if r else 0)
    if rule == "half-up":
        return q + (1 if 2 * r >= DEN else 0)
    if rule == "half-even":
        if 2 * r > DEN:
            return q + 1
        if 2 * r == DEN:
            return q + (q & 1)
        return q
    raise ValueError(rule)


def fit(scope: str, rule: str, k: int, n_file: dict[str, dict[str, int]]) -> dict[str, int]:
    if scope == "global":
        return {c: rnd(rule, k, sum(n_file[f][c] for f in FILES)) for c in CATS}
    return {c: sum(rnd(rule, k, n_file[f][c]) for f in FILES) for c in CATS}


def e1(n_file: dict[str, dict[str, int]]) -> dict[str, Any]:
    per_file = {f: {c: round_half_up(F_FIXED, n_file[f][c]) for c in CATS} for f in FILES}
    got = {c: sum(per_file[f][c] for f in FILES) for c in CATS}
    diff = {c: got[c] - T_C[c] for c in CATS}
    return {
        "f": F_FIXED,
        "n_file_c": n_file,
        "round_half_up_per_file": per_file,
        "sum": got,
        "total": sum(got.values()),
        "T_c": T_C,
        "T_total": sum(T_C.values()),
        "diff": diff,
        "verdict": "EXACT" if all(v == 0 for v in diff.values()) else "NOT-EXACT",
    }


def e2(n_file: dict[str, dict[str, int]]) -> dict[str, Any]:
    # the integer rounding must agree with the project rule used everywhere else
    for k in range(d.GRID_LO, d.GRID_HI + 1):
        for f in FILES:
            for c in CATS:
                if rnd("half-up", k, n_file[f][c]) != round_half_up(k / DEN, n_file[f][c]):
                    raise RuntimeError(f"integer half-up differs from round_half_up at k={k}")
    combos: dict[str, Any] = {}
    exact_by_scope: dict[str, list[tuple[str, int]]] = {s: [] for s in SCOPES}
    for scope in SCOPES:
        for rule in ROUNDINGS:
            ks = [k for k in range(d.GRID_LO, d.GRID_HI + 1) if fit(scope, rule, k, n_file) == T_C]
            combos[f"{scope}/{rule}"] = {"f_intervals": d.intervals(ks), "grid_points": len(ks)}
            exact_by_scope[scope].extend((rule, k) for k in ks)
    pf = sorted(exact_by_scope["per-file"])
    only = pf == [("half-up", round(F_FIXED * DEN))]
    return {
        "grid": [d.GRID_LO / DEN, d.GRID_HI / DEN, 1 / DEN],
        "combinations": combos,
        "per_file_half_up_0.4_is_only_exact_in_per_file_scope": only,
        "per_file_exact_matches": [[rule, k / DEN] for rule, k in pf],
    }


def e3(raw: dict[str, pd.DataFrame]) -> dict[str, Any]:
    frames: dict[str, pd.DataFrame] = {}
    for name, df in raw.items():
        fr = df.rename(columns={"label": nsl_kdd.ATTACK_TYPE_COLUMN}).copy()
        fr[nsl_kdd.CATEGORY_COLUMN] = fr[nsl_kdd.ATTACK_TYPE_COLUMN].map(nsl_kdd.ATTACK_CATEGORY)
        fr[nsl_kdd.LABEL_COLUMN] = (fr[nsl_kdd.CATEGORY_COLUMN] != "normal").astype("int64")
        frames[name] = fr

    def residual(n: int, share: float) -> dict[str, float]:
        n_res = 0 if d.D3_N_LO <= n <= d.D3_N_HI else min(abs(n - d.D3_N_LO), abs(n - d.D3_N_HI))
        return {"n_residual_rows": n_res, "share_residual": share - d.D3_SHARE}

    out: dict[str, Any] = {
        "target_n": [d.D3_N_LO, d.D3_N_HI],
        "target_share": d.D3_SHARE,
        "seeds": SEEDS,
    }

    # W1: per-file dedupe, then per-file stratified 0.4 (counts are seed-independent; all seeds run)
    deduped = {name: d.dedupe(fr) for name, fr in frames.items()}
    w1n: list[int] = []
    w1s: list[float] = []
    for seed in SEEDS:
        parts = [
            stratified_sample(deduped[f], nsl_kdd.CATEGORY_COLUMN, F_FIXED, seed).frame
            for f in FILES
        ]
        cat = pd.concat(parts, ignore_index=True)
        w1n.append(len(cat))
        w1s.append(float(cat[nsl_kdd.LABEL_COLUMN].mean()))
    # W2: per-file stratified 0.4, concatenate, dedupe over the concatenation
    w2n: list[int] = []
    w2s: list[float] = []
    for seed in SEEDS:
        parts = [
            stratified_sample(frames[f], nsl_kdd.CATEGORY_COLUMN, F_FIXED, seed).frame
            for f in FILES
        ]
        cat = d.dedupe(pd.concat(parts, ignore_index=True))
        w2n.append(len(cat))
        w2s.append(float(cat[nsl_kdd.LABEL_COLUMN].mean()))

    out["per_file_rows"] = {f: len(frames[f]) for f in FILES}
    out["per_file_rows_after_dedupe"] = {f: len(deduped[f]) for f in FILES}
    for name, ns, ss in (("W1", w1n, w1s), ("W2", w2n, w2s)):
        out[name] = {
            "n_per_seed": ns,
            "share_per_seed": ss,
            "n_min": min(ns),
            "n_max": max(ns),
            "n_mean": sum(ns) / len(ns),
            "share_min": min(ss),
            "share_max": max(ss),
            # residual taken at the seed whose n is nearest the target window
            "residual_best_seed": min(
                (residual(n, s) for n, s in zip(ns, ss, strict=True)),
                key=lambda r: r["n_residual_rows"],
            ),
            "residual_mean_n": residual(round(sum(ns) / len(ns)), sum(ss) / len(ss)),
        }
    return out


def main() -> int:
    manifest_sha, hashes = d.verify_files()
    script_sha = d.sha256_of(Path(__file__).resolve())
    helper_sha = d.sha256_of(HERE / "data_nsl_kdd.py")
    base = ROOT / "data" / "raw" / "nsl_kdd"
    raw = {
        "Train+": nsl_kdd.read_nsl_kdd_file(base / nsl_kdd.TRAIN_FILE),
        "Test+": nsl_kdd.read_nsl_kdd_file(base / nsl_kdd.TEST_FILE),
    }
    n_file: dict[str, dict[str, int]] = {}
    for name, df in raw.items():
        cat = df["label"].map(nsl_kdd.ATTACK_CATEGORY)
        n_file[name] = {c: int((cat == c).sum()) for c in CATS}

    r1 = e1(n_file)
    print(
        f"E1 {r1['verdict']}  sum={r1['sum']}  total={r1['total']} (Table 5 {r1['T_total']})  "
        f"diff={r1['diff']}"
    )
    r2 = e2(n_file)
    for key, val in r2["combinations"].items():
        print(f"E2 {key:22s} f={val['f_intervals']}  ({val['grid_points']} grid points)")
    print(
        "E2 per-file/half-up/0.4 is the only exact match in per-file scope: "
        f"{r2['per_file_half_up_0.4_is_only_exact_in_per_file_scope']}  "
        f"matches={r2['per_file_exact_matches']}"
    )
    r3 = e3(raw)
    for w in ("W1", "W2"):
        x = r3[w]
        print(
            f"E3 {w}  n=[{x['n_min']},{x['n_max']}] mean={x['n_mean']:.1f}  "
            f"share=[{x['share_min']:.4f},{x['share_max']:.4f}]  "
            f"residual(best seed)={x['residual_best_seed']}  residual(mean)={x['residual_mean_n']}"
        )

    run_hash = hashlib.sha256((manifest_sha + script_sha).encode()).hexdigest()
    sidecar = {
        "script": "docs/evidence/data_nsl_kdd_perfile.py",
        "script_sha256": script_sha,
        "helper_script_sha256": {"docs/evidence/data_nsl_kdd.py": helper_sha},
        "manifest_sha256": manifest_sha,
        "data_sha256": hashes,
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "seeds": SEEDS,
        "utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tags": ["VERIFIED-DATA", "POST-HOC"],
        "E1": r1,
        "E2": r2,
        "E3": r3,
    }
    d.LOGS.mkdir(parents=True, exist_ok=True)
    out = d.LOGS / f"data_nsl_kdd_perfile_{run_hash[:16]}.json"
    out.write_text(json.dumps(sidecar, indent=2, sort_keys=True) + "\n")
    print(f"sidecar: {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
