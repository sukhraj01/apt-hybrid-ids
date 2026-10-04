"""M5c: the end-to-end run on CIC-IDS2017, both modes (docs/DEVIATIONS.md DEV-31).

`Destination Port` (the brief's "Dst Port") STAYS A MODEL FEATURE in this run, the paper's own
protocol (DEV-08); the honest-mode ablation is a later, separate session.

PRE-REGISTERED PIPELINE (frozen in `configs/cic_ids2017_m5.yaml`, `src/apt_ids/bench/` before any
real-data number existed; session file 2026-10-04-24). Positive class = attack.

  paper_mode  (seeds 0, 1, 2; `paper-sN`):
    S0 (eight MachineLearningCVE day files, 2,830,743 rows, 78 float64 features) -> per-file
    stratified sample by attack_category within source_file (f = 0.02, round half up, seed;
    Table 4, DEV-16/DEV-21) -> stateless row filters (NaN/inf drop, then duplicates on features +
    binary label; SAMPLE THEN CLEAN = DEV-23's D3(b)) -> one-hot step (the paper's Fig. 8 Protocol
    one-hot: NOT APPLICABLE, the 78-feature S0 has no Protocol column and no non-numeric feature;
    DEV-31 item 3) -> SMOTETomek (imbalanced-learn defaults, random_state = seed) on the FULL
    data -> one unstratified 70:30 split (seed) -> Pearson > 0.90 drop (both `Fwd Header Length`
    columns are in S0; exactly one survives), mutual-information top 30, StandardScaler, all
    fitted on the TRAIN split only -> each model fitted on train, metrics on the test split.
  honest_mode (seed 0, 5 stratified folds; arms `honest-U-s0` and `honest-B-s0`):
    the same frame up to and including the (empty) one-hot step, then stratified 5-fold on the
    UNBALANCED rows; per fold Pearson / MI / scaler fitted on the TRAIN fold only; arm U no
    balancing, arm B SMOTETomek on the TRAIN fold only; the test fold is never resampled;
    metrics per fold, then mean and sample std (ddof 1) over folds. source_file, label,
    attack_type and attack_category are forbidden model inputs.
  Models: the 14 paper models + hybrid_proba_avg, registry defaults, n_jobs = 1; svm and
  kernel_svm are capped at 10^8 libsvm iterations, a capped fit is NOT RUN (DEV-30 Am. 1).
  Metrics (eval/metrics.py only): accuracy, precision, recall, specificity, F1, FPR, FNR,
  confusion matrix, paper_auc (hard-label, F1), roc_auc and pr_auc from predict_proba.
  No tuning, no extra arms, no extra seeds, no re-run to improve a number. A model that raises
  is recorded NOT RUN with its error; it is never dropped silently.
  RUN GUARD: a model run refuses to start on a dirty git tree. `--allow-dirty` is for plumbing
  checks only; such runs are never written to RESULTS.md.

The data directory is read-only; the only writes are the run logs under --out-dir.

  python scripts/run_cic_ids2017.py                      # every run of the study
  python scripts/run_cic_ids2017.py --runs paper-s0      # selected runs (split over processes)
  python scripts/run_cic_ids2017.py --stages-only        # stage counts, no model, no metric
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
        default_config=ROOT / "configs" / "cic_ids2017_m5.yaml",
        description=__doc__ or "",
    )


if __name__ == "__main__":
    sys.exit(main())
