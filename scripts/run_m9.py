"""M9: the cross-day generalization and repair study on CIC-IDS2017 (docs/DEVIATIONS.md DEV-38).

PRE-REGISTERED DESIGN (frozen in `configs/m9_crossday.yaml`, `src/apt_ids/bench/crossday.py` and
DEV-38 before any M9 number existed; session file 2026-10-08-31). Positive class = attack.

  Data: the full cleaned CIC-IDS2017 (no sampling; NaN/inf rows and exact duplicates dropped).
  Splits: X0 stratified random 70:30 (split seed = model seed); X1 Monday-Wednesday -> Thursday-
    Friday; X2 Monday-Thursday -> Friday. Within the train rows one fixed stratified 80:20
    fit / validation partition; every arm trains on the fit rows only.
  Preprocessing, fitted on the fit rows: Pearson > 0.90, MI top 30 on a seeded stratified
    200,000-row subsample, StandardScaler. No SMOTETomek.
  Arms: A0 hybrid_combo; A1 hybrid_proba_avg; R1 = A1 with class weights; R2 = A1 with a
    validation-selected threshold (lowest with validation FPR <= 1%); R3 = R1 + R2; D1 = A1
    without Destination Port; references random_forest, xgboost, logistic_regression,
    decision_tree at registry defaults.
  Hypotheses (closed set): H-gap, H-port, H-weight, H-threshold, H-or (DEV-38 item 8).
  RUN GUARD: a model run refuses to start on a dirty git tree; DISK GUARD: --min-free-gib.
  `--counts-only` loads, cleans, splits and trains nothing.

  python scripts/run_m9.py --counts-only --counts-json DIR/counts.json
  python scripts/run_m9.py --splits X1 --seeds 0 --n-jobs 4 --out-dir DIR
"""

from __future__ import annotations

import sys
from pathlib import Path

from apt_ids.bench.crossday_cli import main as run_main

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    return run_main(argv, root=ROOT, description=__doc__ or "")


if __name__ == "__main__":
    sys.exit(main())
