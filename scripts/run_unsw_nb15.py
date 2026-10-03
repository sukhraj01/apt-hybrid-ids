"""M5b: the end-to-end run on UNSW-NB15 (partition source), both modes (docs/DEVIATIONS.md DEV-30).

TABLE 6 IS NOT REPRODUCED. This is a choice of experimental frame, not a claim about what the
paper used (DEV-10 Am. 3, DEV-19 Am. 2).

PRE-REGISTERED PIPELINE (frozen in `configs/unsw_nb15_m5.yaml`, `src/apt_ids/bench/` before any
real-data number existed; session file 2026-10-03-23). Positive class = attack.

  paper_mode  (seeds 0, 1, 2; `paper-sN`):
    S0 (partition files, training then testing, 257,673 rows) -> keep source_file ==
    UNSW_NB15_testing-set (candidate C2 of docs/evidence/data_unsw_nb15.py) -> keep the seven
    Table 6 classes (Generic, Normal, Exploits, DoS, Fuzzers, Reconnaissance, Analysis) -> NO
    sampling step -> stateless row filters (NaN/inf drop, then duplicates on features + binary
    label; `id` and `source_file` are metadata) -> one-hot of proto/service/state ->
    SMOTETomek (imbalanced-learn defaults, random_state = seed) on the FULL data -> one
    unstratified 70:30 split (seed) -> Pearson > 0.90 drop, mutual-information top 30,
    StandardScaler, all fitted on the TRAIN split only -> each model fitted on train, metrics on
    the test split.
  honest_mode (seed 0, 5 stratified folds; arms `honest-U-s0` and `honest-B-s0`):
    the same frame up to and including the one-hot, then stratified 5-fold on the UNBALANCED
    rows; per fold Pearson / MI / scaler fitted on the TRAIN fold only; arm U no balancing, arm B
    SMOTETomek on the TRAIN fold only; the test fold is never resampled; metrics per fold, then
    mean and sample std (ddof 1) over folds.
  Models: the 14 paper models + hybrid_proba_avg, registry defaults, n_jobs = 1.
  Metrics (eval/metrics.py only): accuracy, precision, recall, specificity, F1, FPR, FNR,
  confusion matrix, paper_auc (hard-label, F1), roc_auc and pr_auc from predict_proba.
  No tuning, no extra arms, no extra seeds, no re-run to improve a number. A model that raises
  is recorded NOT RUN with its error; it is never dropped silently.
  RUN GUARD: a model run refuses to start on a dirty git tree. `--allow-dirty` is for plumbing
  checks only; such runs are never written to RESULTS.md.

The data directory is read-only; the only writes are the run logs under --out-dir.

  python scripts/run_unsw_nb15.py                      # every run of the study
  python scripts/run_unsw_nb15.py --runs paper-s0      # selected runs (split over processes)
  python scripts/run_unsw_nb15.py --stages-only        # stage counts, no model, no metric
"""

from __future__ import annotations

import sys
from pathlib import Path

from apt_ids.bench.cli import main as run_main

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    return run_main(
        argv,
        root=ROOT,
        default_config=ROOT / "configs" / "unsw_nb15_m5.yaml",
        description=__doc__ or "",
    )


if __name__ == "__main__":
    sys.exit(main())
