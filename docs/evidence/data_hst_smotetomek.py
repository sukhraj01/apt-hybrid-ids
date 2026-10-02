#!/usr/bin/env python3
"""H-ST: does sample -> clean -> SMOTETomek -> 70:30 split explain the paper's final n and class share?

PRE-REGISTERED, written and committed before any real count was computed (session 2026-10-02-19,
M3). The criteria below are fixed by the planner's prompt (logged verbatim in
sessions/2026-10-02-19-m3-preprocess-balance-hst.md); a REFUTED outcome is a finished, successful
result. No variants, no widened windows, no retuning: follow-up ideas become open questions, not
extra runs.

Hypothesis H-ST. The paper's final dataset size n_final and class share are explained by: sample
(per-file stratified rule, the established f: NSL-KDD 0.4, CIC-IDS2017 0.02, CSE-CIC-IDS2018 0.002,
half_up, apt_ids.data.sampling) -> clean (apt_ids.preprocess.rows: drop rows with NaN or +-inf in a
feature, then drop duplicates on feature_columns() + the binary label; never metadata, source_file,
the category or the raw label) -> SMOTETomek (apt_ids.balance.smote_tomek, imbalanced-learn defaults
except random_state) on the full cleaned data -> 70:30 stratified split.
Arithmetic: n_final = 2*B - 2*L, where B is the benign count after cleaning and L the number of
Tomek links removed (each link removes one benign and one attack row; SMOTE with the default
sampling_strategy raises the attack class to B first), so the final share is expected near .5.

Datasets: NSL-KDD (f = 0.4), CIC-IDS2017 (f = 0.02), CSE-CIC-IDS2018 (f = 0.002). UNSW-NB15 is
excluded (source unresolved, Table 6 not reproduced; DEV-19 Am. 2).

Targets (F4, hybrid test matrices): n_final windows NSL-KDD [57,771, 57,773]; CIC-IDS2017
[89,051, 89,053]; CSE-CIC-IDS2018 [51,941, 51,943]. Test-set attack prevalence (report only, no
verdict): .463 (NSL-KDD), .502 (CIC-IDS2017), .498 (CSE-CIC-IDS2018).

Cleaning variants (exactly the ones pre-registered earlier; names as in the session files):
  NSL-KDD (session 9, data_nsl_kdd.py D3): V1 = dedupe S0, then sample; V2 = sample, then dedupe.
  CIC-IDS2017 (session 15, data_cic_ids2017.py D3): D3(a) = clean first, then sample; D3(b) =
    sample first, then clean.
  CSE-CIC-IDS2018 (session 17, data_cse_cic_ids2018.py D3): D3 = sample, then clean (the only
    variant: dedupe-before-sample would need a global hash of 16.2 M rows, infeasible on the dev
    box).
  "Clean" is always the Part-B code: drop_nonfinite then drop_duplicates (key = feature_columns() +
  binary label). Two stated differences from the earlier scripts, both fixed here before any count:
  (i) the earlier NSL-KDD V1/V2 sampled globally (the per-file rule was found in session 10, after
  them) and keyed duplicates on the 41 features + the raw attack-type string; here sampling is
  per-file (the prompt's "per-file rule") and the key is rows.dedupe_key (no raw label). The run
  reports, as a diagnostic and not a variant, the S0 duplicate count under both keys. (ii) NSL-KDD's
  Train+ and Test+ are separate source files, so V1's dedupe over S0 still crosses files.

Feature-space variants for the SMOTETomek step (a closed family of exactly two):
  FS_unscaled: the feature columns as loaded, with categorical columns one-hot encoded
    (NSL-KDD protocol_type, service, flag; CSE-CIC-IDS2018 Protocol; CIC-IDS2017 has none) by
    preprocess.features.OneHotEncoder fitted on the full cleaned frame; no scaling before
    SMOTETomek (the paper balances first and standardises after the split).
  FS_scaled: FS_unscaled followed by preprocess.features.Standardizer fitted on the full cleaned
    frame before SMOTETomek. Sensitivity check only.

Seeds: one seed s in {0, 1, 2, 3, 4} drives both the per-file sampling and SMOTETomek in the same run
(5 runs per cell, not 25). Reported per cell: min and max of n_final and of the share over the
five.

Status per (dataset, cleaning variant, feature-space variant), on the range [min, max] of n_final
over the five seeds against the window [lo, hi]:
  SUPPORTED iff the range intersects the window (min <= hi and max >= lo);
  NEAR iff it does not intersect but the gap from the nearer window edge to the nearest end of the
    range is <= 1% of that window edge (gap <= 0.01 * edge);
  REFUTED otherwise.
Also reported per cell, no verdict: B (benign rows after cleaning), the attack count before
SMOTETomek, the synthetic count, L (Tomek links removed, derived: B minus the final benign count,
checked equal to the attack-side loss), n_final, the final share, and the attack prevalence of the
test part of a 70:30 stratified split (sklearn train_test_split, test_size 0.3, stratify, random_state
= the seed) against the target. Rows dropped per cleaning filter are reported too.
No other variants may be added after seeing results. A negative result is a finished session.

Fixed output: one block per dataset, one verdict line per (cleaning variant, feature space) cell,
and (with --write-sidecar only; read-only otherwise)
results/logs/data_hst_smotetomek_<first 16 hex of sha256(manifest_sha256 + script_sha256)>.json,
where manifest_sha256 is the sha256 of the sorted "dataset/name:sha256" lines of every data file
used, each checked against docs/evidence/provenance/<dataset>.json (a mismatch is a script failure,
exit 1; the verification routines are those of the three earlier scripts, imported unchanged).
The sidecar records the data file SHA-256s, the script SHA-256, the Python / pandas / numpy /
scikit-learn / imbalanced-learn versions, the machine, peak RSS, per-stage run times and all numbers.
Exit 0 whatever the verdicts; exit 1 only if the script itself fails. Tag: [VERIFIED-DATA].

Run: .venv/bin/python docs/evidence/data_hst_smotetomek.py [--datasets nsl_kdd cic_ids2017
     cse_cic_ids2018] [--chunk-rows N] [--write-sidecar]
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import platform
import resource
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import imblearn
import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import train_test_split

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apt_ids.balance.smote_tomek import smote_tomek  # noqa: E402
from apt_ids.data import cic_ids2017, cic_ids2018, nsl_kdd  # noqa: E402
from apt_ids.data.contract import LoaderError  # noqa: E402
from apt_ids.data.sampling import sample_streaming_seeds, stratified_sample  # noqa: E402
from apt_ids.preprocess.features import OneHotEncoder, Standardizer  # noqa: E402
from apt_ids.preprocess.rows import clean_rows, dedupe_key  # noqa: E402
from apt_ids.util.config import DatasetConfig  # noqa: E402

LOGS = ROOT / "results" / "logs"
SEEDS = (0, 1, 2, 3, 4)
FS_NAMES = ("FS_unscaled", "FS_scaled")
NEAR_FRACTION = 0.01
TEST_SIZE = 0.3


@dataclass(frozen=True)
class Spec:
    """One dataset's fixed protocol constants."""

    key: str
    frac: float
    window: tuple[int, int]
    target_prevalence: float
    categorical: tuple[str, ...]
    variants: tuple[str, ...]


SPECS: dict[str, Spec] = {
    "nsl_kdd": Spec(
        "nsl_kdd", 0.4, (57_771, 57_773), 0.463, ("protocol_type", "service", "flag"), ("V1", "V2")
    ),
    "cic_ids2017": Spec(
        "cic_ids2017",
        0.02,
        (89_051, 89_053),
        0.502,
        (),
        ("D3(a) clean-then-sample", "D3(b) sample-then-clean"),
    ),
    "cse_cic_ids2018": Spec(
        "cse_cic_ids2018", 0.002, (51_941, 51_943), 0.498, ("Protocol",), ("D3 sample-then-clean",)
    ),
}


# ------------------------------------------------------------------------------------ verdict
def status(n_min: int, n_max: int, window: tuple[int, int]) -> str:
    """SUPPORTED / NEAR / REFUTED for the n_final range [n_min, n_max] against ``window``."""
    lo, hi = window
    if n_min <= hi and n_max >= lo:
        return "SUPPORTED"
    gap, edge = (lo - n_max, lo) if n_max < lo else (n_min - hi, hi)
    return "NEAR" if gap <= NEAR_FRACTION * edge else "REFUTED"


# --------------------------------------------------------------------------- one SMOTETomek run
def feature_space(
    cleaned: pd.DataFrame, features: Sequence[str], categorical: Sequence[str], fs: str
) -> pd.DataFrame:
    """The matrix handed to SMOTETomek: FS_unscaled, or FS_scaled (fitted on all cleaned rows)."""
    if fs not in FS_NAMES:
        raise ValueError(f"unknown feature space {fs!r}")
    x = cleaned[list(features)]
    x = OneHotEncoder(categorical).fit(x).transform(x)
    x = x.astype("float64")
    if fs == "FS_scaled":
        x = Standardizer().fit(x).transform(x)
    return x


def run_one(
    cleaned: pd.DataFrame,
    features: Sequence[str],
    label: str,
    categorical: Sequence[str],
    fs: str,
    seed: int,
) -> dict[str, Any]:
    """SMOTETomek on one cleaned frame; counts, share and the 70:30 test prevalence."""
    x = feature_space(cleaned, features, categorical, fs)
    y = cleaned[label].reset_index(drop=True)
    x = x.reset_index(drop=True)
    x_res, y_res, rep = smote_tomek(x, y, seed)
    n_final = len(y_res)
    benign_before = rep.n_before[0]
    lost_benign = rep.n_after_smote[0] - rep.n_after[0]
    lost_attack = rep.n_after_smote[1] - rep.n_after[1]
    _, y_test = train_test_split(y_res, test_size=TEST_SIZE, stratify=y_res, random_state=seed)
    return {
        "seed": seed,
        "B": benign_before,
        "attack_before": rep.n_before[1],
        "synthetic": rep.synthetic,
        "L": rep.tomek_links_removed,
        "lost_benign": lost_benign,
        "lost_attack": lost_attack,
        "n_final": n_final,
        "n_benign_final": rep.n_after[0],
        "n_attack_final": rep.n_after[1],
        "share": float(y_res.mean()),
        "n_test": len(y_test),
        "test_prevalence": float(y_test.mean()),
        "formula_2B_minus_2L": (
            2 * benign_before - 2 * rep.tomek_links_removed
            if rep.tomek_links_removed is not None
            else None
        ),
    }


def summarise_cell(runs: list[dict[str, Any]], spec: Spec) -> dict[str, Any]:
    """Range over the five seeds, the verdict and the report-only prevalence comparison."""
    n = [r["n_final"] for r in runs]
    sh = [r["share"] for r in runs]
    tp = [r["test_prevalence"] for r in runs]
    links = [r["L"] for r in runs if r["L"] is not None]
    return {
        "n_final_min": min(n),
        "n_final_max": max(n),
        "window": list(spec.window),
        "status": status(min(n), max(n), spec.window),
        "share_min": min(sh),
        "share_max": max(sh),
        "test_prevalence_min": min(tp),
        "test_prevalence_max": max(tp),
        "target_prevalence": spec.target_prevalence,
        "B_min": min(r["B"] for r in runs),
        "B_max": max(r["B"] for r in runs),
        "L_min": min(links) if links else None,
        "L_max": max(links) if links else None,
        "synthetic_min": min(r["synthetic"] for r in runs),
        "synthetic_max": max(r["synthetic"] for r in runs),
        "runs": runs,
    }


def run_variant(
    cleaned_by_seed: dict[int, pd.DataFrame],
    features: Sequence[str],
    label: str,
    spec: Spec,
    fs_names: Sequence[str] = FS_NAMES,
    log: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """All feature spaces of one cleaning variant: one cell per feature space."""
    out: dict[str, Any] = {}
    for fs in fs_names:
        runs = []
        for seed in SEEDS:
            t = time.time()
            runs.append(run_one(cleaned_by_seed[seed], features, label, spec.categorical, fs, seed))
            if log is not None:
                log(
                    f"    {fs} seed {seed}: n_final {runs[-1]['n_final']:,} ({time.time() - t:.0f}s)"
                )
        out[fs] = summarise_cell(runs, spec)
    return out


# ----------------------------------------------------------------------------------- cleaning
def clean_report(
    frame: pd.DataFrame, features: Sequence[str], label: str
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Part-B cleaning of one frame; returns the cleaned frame and the rows dropped per filter."""
    res = clean_rows(frame, features, label)
    return res.frame, {
        "rows_in": len(frame),
        "dropped_nonfinite": res.dropped("nonfinite"),
        "dropped_duplicates": res.dropped("duplicates"),
        "rows_out": len(res.frame),
    }


def cleaned_orders(
    s0: pd.DataFrame,
    features: Sequence[str],
    label: str,
    category: str,
    frac: float,
    variants: tuple[str, str],
) -> tuple[dict[str, dict[int, pd.DataFrame]], dict[str, Any]]:
    """The two orders of one dataset held fully in memory: (clean-then-sample, sample-then-clean).

    ``variants[0]`` is clean-then-sample (NSL-KDD V1, CIC-IDS2017 D3(a)); ``variants[1]`` is
    sample-then-clean (V2, D3(b)). Sampling is per-file (``within="source_file"``), half_up.
    """
    cleaned_s0, rep_a = clean_report(s0, features, label)
    out: dict[str, dict[int, pd.DataFrame]] = {variants[0]: {}, variants[1]: {}}
    reports: dict[str, Any] = {
        variants[0]: {"clean_s0": rep_a, "per_seed": {}},
        variants[1]: {"per_seed": {}},
    }
    for seed in SEEDS:
        a = stratified_sample(cleaned_s0, category, frac, seed, within="source_file")
        out[variants[0]][seed] = a.frame
        reports[variants[0]]["per_seed"][seed] = {"sampled_n": len(a.frame)}
        b = stratified_sample(s0, category, frac, seed, within="source_file")
        cleaned_b, rep_b = clean_report(b.frame, features, label)
        out[variants[1]][seed] = cleaned_b
        reports[variants[1]]["per_seed"][seed] = {"sampled_n": len(b.frame), **rep_b}
    return out, reports


# --------------------------------------------------------------------- provenance and machine
def _sibling(name: str) -> Any:
    sys.path.insert(0, str(HERE))
    return importlib.import_module(name)


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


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


def say(msg: str) -> None:
    sys.stdout.write(msg + "\n")
    sys.stdout.flush()


# ------------------------------------------------------------------------------------ datasets
def do_nsl_kdd(spec: Spec) -> dict[str, Any]:
    ev = _sibling("data_nsl_kdd")
    manifest, hashes = ev.verify_files()
    config = DatasetConfig("nsl_kdd", ROOT / "data" / "raw" / "nsl_kdd", None)
    ds = nsl_kdd.load(config, 0)
    features = ds.feature_columns()
    s0 = ds.frame
    diag = {
        "s0_rows": len(s0),
        "s0_dups_key_features_binary_label": int(
            s0.duplicated(subset=dedupe_key(features, ds.label_column)).sum()
        ),
        "s0_dups_key_features_raw_label": int(
            s0.duplicated(subset=[*features, nsl_kdd.ATTACK_TYPE_COLUMN]).sum()
        ),
    }
    say(
        f"  S0 {len(s0):,} rows; duplicates under rows.dedupe_key {diag['s0_dups_key_features_binary_label']:,},"
        f" under the session-9 key (raw label) {diag['s0_dups_key_features_raw_label']:,} (diagnostic)"
    )
    orders, reports = cleaned_orders(
        s0,
        features,
        ds.label_column,
        ds.category_column,
        spec.frac,
        (spec.variants[0], spec.variants[1]),
    )
    cells = {
        v: run_variant(orders[v], features, ds.label_column, spec, log=say) for v in spec.variants
    }
    return {
        "manifest": manifest,
        "hashes": hashes,
        "diagnostic": diag,
        "cleaning": reports,
        "cells": cells,
    }


def do_cic_ids2017(spec: Spec) -> dict[str, Any]:
    ev = _sibling("data_cic_ids2017")
    base = ROOT / "data" / "raw" / "cic_ids2017"
    manifest, hashes = ev.verify_files(base)
    config = DatasetConfig("cic_ids2017", base, None)
    ds = cic_ids2017.load(config, 0)
    features = ds.feature_columns()
    say(f"  S0 {len(ds.frame):,} rows")
    orders, reports = cleaned_orders(
        ds.frame,
        features,
        ds.label_column,
        ds.category_column,
        spec.frac,
        (spec.variants[0], spec.variants[1]),
    )
    del ds
    cells = {v: run_variant(orders[v], features, "label", spec, log=say) for v in spec.variants}
    return {"manifest": manifest, "hashes": hashes, "cleaning": reports, "cells": cells}


def do_cse_cic_ids2018(spec: Spec, chunk_rows: int) -> dict[str, Any]:
    ev = _sibling("data_cse_cic_ids2018")
    base = ROOT / "data" / "raw" / "cse_cic_ids2018"
    manifest, hashes = ev.verify_files(base)
    config = DatasetConfig("cse_cic_ids2018", base, None)
    sampled = sample_streaming_seeds(
        cic_ids2018.chunk_source(config, chunk_rows),
        cic_ids2018.CATEGORY_COLUMN,
        spec.frac,
        list(SEEDS),
        per_file=True,
    )
    non_features = {
        cic_ids2018.LABEL_COLUMN,
        cic_ids2018.CATEGORY_COLUMN,
        cic_ids2018.ATTACK_TYPE_COLUMN,
        cic_ids2018.SOURCE_FILE_COLUMN,
        cic_ids2018.TIMESTAMP_COLUMN,
    }
    variant = spec.variants[0]
    cleaned: dict[int, pd.DataFrame] = {}
    per_seed: dict[int, Any] = {}
    features: list[str] = []
    for seed in SEEDS:
        frame = sampled[seed].frame
        features = [c for c in frame.columns if c not in non_features]
        cleaned[seed], rep = clean_report(frame, features, cic_ids2018.LABEL_COLUMN)
        per_seed[seed] = {"sampled_n": len(frame), **rep}
    del sampled
    cells = {variant: run_variant(cleaned, features, cic_ids2018.LABEL_COLUMN, spec, log=say)}
    return {
        "manifest": manifest,
        "hashes": hashes,
        "cleaning": {variant: {"per_seed": per_seed}},
        "cells": cells,
    }


# -------------------------------------------------------------------------------------- report
def report(name: str, spec: Spec, res: dict[str, Any]) -> None:
    say(
        f"== {name} (f = {spec.frac}) window n_final {list(spec.window)}, target prevalence "
        f"{spec.target_prevalence}"
    )
    for variant, fs_cells in res["cells"].items():
        for fs, cell in fs_cells.items():
            say(
                f"H-ST {name} | {variant} | {fs}: n_final [{cell['n_final_min']:,}, {cell['n_final_max']:,}] "
                f"vs window {cell['window']} -> {cell['status']}; share [{cell['share_min']:.4f}, "
                f"{cell['share_max']:.4f}]; test prevalence [{cell['test_prevalence_min']:.4f}, "
                f"{cell['test_prevalence_max']:.4f}] vs {cell['target_prevalence']}; B "
                f"[{cell['B_min']:,}, {cell['B_max']:,}]; L [{cell['L_min']}, {cell['L_max']}]; synthetic "
                f"[{cell['synthetic_min']:,}, {cell['synthetic_max']:,}]"
            )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--datasets", nargs="+", default=list(SPECS), choices=list(SPECS))
    ap.add_argument("--chunk-rows", type=int, default=cic_ids2018.DEFAULT_CHUNK_ROWS)
    ap.add_argument("--write-sidecar", action="store_true")
    args = ap.parse_args()
    results: dict[str, Any] = {}
    timings: dict[str, float] = {}
    t0 = time.time()
    try:
        for name in args.datasets:
            spec = SPECS[name]
            say(f"[{name}]")
            t = time.time()
            if name == "nsl_kdd":
                results[name] = do_nsl_kdd(spec)
            elif name == "cic_ids2017":
                results[name] = do_cic_ids2017(spec)
            else:
                results[name] = do_cse_cic_ids2018(spec, args.chunk_rows)
            timings[name] = time.time() - t
            report(name, spec, results[name])
        timings["total"] = time.time() - t0
    except (RuntimeError, LoaderError, OSError, ValueError) as exc:
        sys.stderr.write(f"SCRIPT FAILURE: {exc}\n")
        return 1
    say(f"timings (s): { {k: round(v, 1) for k, v in timings.items()} }")
    say(f"peak RSS: {machine_info()['peak_rss_bytes'] / 2**30:.2f} GiB")
    if args.write_sidecar:
        script_sha = sha256_of(Path(__file__).resolve())
        manifest = hashlib.sha256(
            "\n".join(f"{n}:{results[n]['manifest']}" for n in sorted(results)).encode()
        ).hexdigest()
        run_hash = hashlib.sha256((manifest + script_sha).encode()).hexdigest()
        sidecar = {
            "script": "docs/evidence/data_hst_smotetomek.py",
            "script_sha256": script_sha,
            "manifest_sha256": manifest,
            "datasets": list(results),
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scikit_learn": sklearn.__version__,
            "imbalanced_learn": imblearn.__version__,
            "machine": machine_info(),
            "chunk_rows": args.chunk_rows,
            "timings_s": timings,
            "utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tags": ["VERIFIED-DATA"],
            "seeds": list(SEEDS),
            "results": results,
        }
        LOGS.mkdir(parents=True, exist_ok=True)
        out = LOGS / f"data_hst_smotetomek_{run_hash[:16]}.json"
        out.write_text(json.dumps(sidecar, indent=2, sort_keys=True) + "\n")
        say(f"sidecar: {out.relative_to(ROOT)}")
    else:
        say("sidecar: not written (read-only run; pass --write-sidecar)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
