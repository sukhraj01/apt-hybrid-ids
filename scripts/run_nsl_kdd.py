"""M5: the first end-to-end run on NSL-KDD, both modes (docs/DEVIATIONS.md DEV-29).

PRE-REGISTERED PIPELINE (frozen in `configs/nsl_kdd_m5.yaml` and `src/apt_ids/bench/harness.py`
before any real-data number existed; session file 2026-10-03-22). Positive class = attack.

  paper_mode  (seeds 0, 1, 2; `paper-sN`):
    S0 -> per-file stratified sample (by attack_category within source_file, f = 0.4, round half
    up, seed) -> stateless row filters (NaN/inf drop, then duplicates on features + binary label;
    DEV-23's "V2" order, sample-then-clean) -> one-hot of protocol_type/service/flag ->
    SMOTETomek (imbalanced-learn defaults, random_state = seed) on the FULL data -> one
    unstratified 70:30 split (seed) -> Pearson > 0.90 drop, mutual-information top 30,
    StandardScaler, all fitted on the TRAIN split only -> each model fitted on train, metrics on
    the test split.
  honest_mode (seed 0, 5 stratified folds; arms `honest-U-s0` and `honest-B-s0`):
    the same S0 -> sample -> row filters -> one-hot, then stratified 5-fold on the
    UNBALANCED rows;
    per fold Pearson / MI / scaler fitted on the TRAIN fold only; arm U no balancing, arm B
    SMOTETomek on the TRAIN fold only; the test fold is never resampled; metrics per fold, then
    mean and sample std (ddof 1) over folds.
  Models: the 14 paper models + hybrid_proba_avg, registry defaults, n_jobs = 1.
  Metrics (eval/metrics.py only): accuracy, precision, recall, specificity, F1, FPR, FNR,
  confusion matrix, paper_auc (hard-label, F1), roc_auc and pr_auc from predict_proba.
  No tuning, no extra arms, no extra seeds, no re-run to improve a number. A model that raises
  is recorded NOT RUN with its error; it is never dropped silently.

The data directory is read-only; the only writes are the run logs under --out-dir.

  python scripts/run_nsl_kdd.py                      # every run of the study
  python scripts/run_nsl_kdd.py --runs paper-s0      # selected runs (e.g. to split over machines)
  python scripts/run_nsl_kdd.py --stages-only        # S0-S2 counts, no model, no metric
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from apt_ids.bench.study import load_study_config, run_study, stage_counts
from apt_ids.data import nsl_kdd
from apt_ids.util.config import DatasetConfig
from apt_ids.util.logging import configure_logging, get_logger

ROOT = Path(__file__).resolve().parent.parent
_log = get_logger("run_nsl_kdd")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--config", type=Path, default=ROOT / "configs" / "nsl_kdd_m5.yaml")
    parser.add_argument("--data-dir", type=Path, default=None, help="override dataset.raw_dir")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "results" / "logs")
    parser.add_argument("--runs", default=None, help="comma-separated run ids (default: all)")
    parser.add_argument("--stages-only", action="store_true", help="S0-S2 counts only")
    args = parser.parse_args(argv)

    configure_logging("INFO")
    study = load_study_config(args.config)
    raw_dir = (args.data_dir or (ROOT / study.dataset.raw_dir)).resolve()
    ds_config = DatasetConfig(study.dataset.name, raw_dir, study.dataset.sample_frac)
    ds = nsl_kdd.load(ds_config, 0)

    if args.stages_only:
        for seed in study.paper_seeds:
            for stage in stage_counts(study, ds, seed):
                _log.info(
                    "seed %d %s n=%d label=%s", seed, stage.stage, stage.n, stage.label_counts
                )
        return 0

    runs = tuple(args.runs.split(",")) if args.runs else study.run_ids()
    paths = run_study(study, ds, runs, args.out_dir, ROOT)
    for path in paths:
        _log.info("log: %s", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
