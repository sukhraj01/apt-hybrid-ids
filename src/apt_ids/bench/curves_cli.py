"""The curve-run entry point behind ``scripts/run_curves.py`` (docs/DEVIATIONS.md DEV-34 item 7).

One dataset per invocation: loads the dataset's frozen M5 study config, builds S0 with its loader
and runs ``paper-s0`` and ``honest-U-s0`` (fold 0) with curves on, writing ``curves_*.json``. A
run requires a clean git tree and free disk (``bench/guard.py``). It holds no pipeline logic.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from apt_ids.bench.curves import CURVE_RUNS, run_curve_runs
from apt_ids.bench.guard import (
    DEFAULT_MIN_FREE_GIB,
    DirtyTreeError,
    DiskSpaceError,
    check_free_space,
    require_clean_tree,
)
from apt_ids.bench.loaders import load_study_dataset
from apt_ids.bench.study import load_study_config
from apt_ids.eval.metrics import CURVE_GRID_POINTS
from apt_ids.util.logging import configure_logging, get_logger

DATASETS = ("nsl_kdd", "unsw_nb15", "cic_ids2017", "cse_cic_ids2018")
_log = get_logger("run_curves")


def main(argv: list[str] | None, *, root: Path, description: str) -> int:
    """Run the curve runs of one dataset; ``root`` is the repository root."""
    parser = argparse.ArgumentParser(
        description=description, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--dataset", required=True, choices=DATASETS)
    parser.add_argument("--data-dir", type=Path, default=None, help="override dataset.raw_dir")
    parser.add_argument("--out-dir", type=Path, default=root / "results" / "logs")
    parser.add_argument("--runs", default=None, help=f"comma-separated, default {CURVE_RUNS}")
    parser.add_argument("--curve-points", type=int, default=CURVE_GRID_POINTS)
    parser.add_argument("--min-free-gib", type=float, default=DEFAULT_MIN_FREE_GIB)
    parser.add_argument("--allow-dirty", action="store_true", help="plumbing checks only")
    args = parser.parse_args(argv)

    configure_logging("INFO")
    try:
        require_clean_tree(root, args.allow_dirty)
        check_free_space(args.out_dir, args.min_free_gib)
    except DirtyTreeError as exc:
        _log.error("%s", exc)
        return 2
    except DiskSpaceError as exc:
        _log.error("%s", exc)
        return 3
    study = load_study_config(root / "configs" / f"{args.dataset}_m5.yaml")
    runs = tuple(args.runs.split(",")) if args.runs else CURVE_RUNS
    raw_dir = args.data_dir or (root / study.dataset.raw_dir)
    ds = load_study_dataset(study, raw_dir, study.seeds_of(runs))
    for path in run_curve_runs(study, ds, args.out_dir, root, runs, args.curve_points):
        _log.info("log: %s", path)
    return 0
