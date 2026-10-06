"""M6b: the honest-mode analyses (docs/DEVIATIONS.md DEV-33), one dataset per invocation.

PRE-REGISTERED DESIGN (frozen in `configs/m6b_analysis.yaml`, `src/apt_ids/bench/ablation.py` and
DEV-33 before any M6b number existed; session file 2026-10-06-26). Positive class = attack.

  Frame: the dataset's frozen M5 S2 frame (`configs/<dataset>_m5.yaml`, `harness.prepare_s2`),
    fold seed s in {0, 1, 2} driving the sample, `honest_mode_folds(y, s, 5)`, every SMOTETomek
    (imbalanced-learn defaults, random_state = s), the MI selector, every model and the placement
    of synthetic rows in folds. Fitted steps (Pearson > 0.90, MI top 30, StandardScaler) always on
    the TRAIN rows of the arm and fold only.
  Arms, one fold assignment of real rows shared by all:
    H0  real train rows, no balancing; scored on the real test fold (natural view, and view P).
    H1  SMOTETomek on the real train rows only; same test rows and views as H0.
    L*  SMOTETomek on the FULL frame before the folds (the paper's order); real rows keep their
        fold, each surviving synthetic row gets a seeded equal-share fold; train on every resampled
        row outside the test fold; views V_all (real + synthetic), V_real (the real test rows
        Tomek kept) and V_real restricted to the P rows.
  View P: all rows of the test fold's minority class plus a seeded uniform sample of the majority
    class of the same size (prevalence .5), the same rows for every model and arm.
  Metrics: F1, precision, recall, specificity, balanced accuracy, roc_auc, pr_auc (eval/metrics.py).
  Decomposition per model over units (fold seed, fold): D_synth = L*(V_all) - L*(V_real);
    D_leak = L*(V_real) - H1(natural); D_bal = H1(natural) - H0(natural);
    D_prev = H0(natural) - H0(P); mean, sample std, units above zero. No p-values.
  Models: knn, decision_tree, random_forest, xgboost, logistic_regression, naive_bayes,
    hybrid_combo, hybrid_proba_avg, mlp (fold seed 0 only), registry defaults. Not run, by design:
    svm, kernel_svm, cnn, ann, gradient_boosting, adaboost.
  Ablation (CIC-IDS2017 `Destination Port`, CSE `Dst Port` only): arms H0 and L* with the column
    removed before SMOTETomek and any selection; decision_tree and xgboost on the port alone (H0).
  RUN GUARD: a model run refuses to start on a dirty git tree; DISK GUARD: refuses below
  --min-free-gib. `--counts-only` runs the plan (counts, no model, no metric) and writes nothing.
  A model that raises is recorded NOT RUN with its error; nothing is retried or tuned.

The data directory is read-only; the only writes are the logs under --out-dir.

  python scripts/run_m6b.py --dataset nsl_kdd --counts-only
  python scripts/run_m6b.py --dataset cic_ids2017 --seeds 0 --variants main --out-dir DIR
"""

from __future__ import annotations

import sys
from pathlib import Path

from apt_ids.bench.ablation_cli import main as run_main

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    return run_main(argv, root=ROOT, description=__doc__ or "")


if __name__ == "__main__":
    sys.exit(main())
