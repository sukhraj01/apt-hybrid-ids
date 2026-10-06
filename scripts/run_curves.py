"""M7a: the curve run (docs/DEVIATIONS.md DEV-34 item 7), one dataset per invocation.

PRE-REGISTERED (DEV-34, frozen before any M7a number existed; session file 2026-10-06-27).
Each dataset's frozen M5 study config (`configs/<dataset>_m5.yaml`) is run again for exactly two
runs, with the fixed-grid ROC and PR curve of every model's `predict_proba` scores logged next to
the usual scalar metrics:

  paper-s0       `paper_mode`, seed 0 (all 15 models).
  honest-U-s0    `honest_mode` arm U, seed 0, FOLD 0 ONLY (all 15 models).

Grid: 200 points, g_i = i / 199 on FPR (ROC: largest TPR among operating points with FPR <= g)
and on recall (PR: largest precision among operating points with recall >= g). The stored
`roc_auc` / `pr_auc` are the scalars of the same metrics row. `svm` / `kernel_svm` keep the 10^8
libsvm cap: a capped fit is NOT RUN. No step, config value, seed, model setting or fold plan
differs from the M5 run of the same name, so each `curves_*.json` has the config hash of its
`run_*.json` and the sanity gate (`scripts/report_curves.py`) compares them scalar by scalar.
RUN GUARD: refuses a dirty git tree. DISK GUARD: refuses below --min-free-gib. Logs go to --out-dir
(keep it OUTSIDE the git clone, one directory per job); the data directory is read-only.

  python scripts/run_curves.py --dataset nsl_kdd --out-dir DIR
  python scripts/run_curves.py --dataset cic_ids2017 --data-dir D --runs honest-U-s0 --out-dir DIR
"""

from __future__ import annotations

import sys
from pathlib import Path

from apt_ids.bench.curves_cli import main as run_main

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    return run_main(argv, root=ROOT, description=__doc__ or "")


if __name__ == "__main__":
    sys.exit(main())
