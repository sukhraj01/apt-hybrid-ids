"""M7b: SHAP of the random forest and XGBoost (docs/DEVIATIONS.md DEV-36), one dataset a call.

PRE-REGISTERED (DEV-36, frozen before any M7b number existed; session file 2026-10-07-29).
Each dataset's frozen M5 study config (`configs/<dataset>_m5.yaml`) is used for exactly two units:

  paper-s0       `paper_mode`, seed 0: explain the test split of the 70:30 split.
  honest-U-s0    `honest_mode` arm U, fold seed 0, FOLD 0 ONLY: explain the test fold.

`random_forest` and `xgboost` are re-trained through the frozen pipeline pieces with the study's
own config; the sanity gate compares their ten metrics and confusion counts, the split sizes and
label counts, the selected features and (where the log has it) the MI ranking with the committed
`run_*` log of the same config hash, EXACTLY (exit 5 if any differs; the log is written anyway and
nothing is re-run to change it). `shap.TreeExplainer` (defaults), class 1, on a fixed seeded
subsample of 2,000 test rows (all if fewer), each model in its native space (random_forest:
probability, xgboost: log-odds). The log holds per-feature aggregates only (mean |SHAP|, MI
comparison, binned swarm summaries): no per-row value is written. RUN GUARD: refuses a dirty git
tree. DISK GUARD: refuses below --min-free-gib. Logs go to --out-dir (keep it OUTSIDE the git
clone, one directory per job); the data directory is read-only.

  python scripts/run_shap.py --dataset nsl_kdd --out-dir DIR
  python scripts/run_shap.py --dataset cic_ids2017 --data-dir D --units honest-U-s0 --out-dir DIR
"""

from __future__ import annotations

import sys
from pathlib import Path

from apt_ids.bench.shap_cli import main as run_main

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    return run_main(argv, root=ROOT, description=__doc__ or "")


if __name__ == "__main__":
    sys.exit(main())
