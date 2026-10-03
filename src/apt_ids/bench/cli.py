"""The generalized study runner behind ``scripts/run_<dataset>.py`` (docs/DEVIATIONS.md DEV-30).

One entry point for every dataset: it loads the study YAML, builds S0 with the dataset's loader,
and either prints stage counts (``--stages-only``, no model, no metric, no clean tree needed) or
runs the named runs through ``bench/study.py`` and writes one log per run. A model run requires a
clean git tree (``bench/guard.py``). It holds no pipeline logic.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from apt_ids.bench.guard import DirtyTreeError, require_clean_tree
from apt_ids.bench.loaders import load_study_dataset
from apt_ids.bench.study import load_study_config, run_study, stage_counts
from apt_ids.util.logging import configure_logging, get_logger

_log = get_logger("run_study")


def main(argv: list[str] | None, *, root: Path, default_config: Path, description: str) -> int:
    """Run (part of) the study in ``default_config``; ``root`` is the repository root."""
    parser = argparse.ArgumentParser(
        description=description, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--config", type=Path, default=default_config)
    parser.add_argument("--data-dir", type=Path, default=None, help="override dataset.raw_dir")
    parser.add_argument("--out-dir", type=Path, default=root / "results" / "logs")
    parser.add_argument("--runs", default=None, help="comma-separated run ids (default: all)")
    parser.add_argument("--stages-only", action="store_true", help="S0-S2 counts only")
    parser.add_argument(
        "--allow-dirty",
        action="store_true",
        help="plumbing checks only: run on a dirty git tree (never recorded in RESULTS.md)",
    )
    args = parser.parse_args(argv)

    configure_logging("INFO")
    study = load_study_config(args.config)
    if not args.stages_only:
        try:
            require_clean_tree(root, args.allow_dirty)
        except DirtyTreeError as exc:
            _log.error("%s", exc)
            return 2
    raw_dir = args.data_dir or (root / study.dataset.raw_dir)
    ds = load_study_dataset(study, raw_dir)

    if args.stages_only:
        for seed in study.paper_seeds:
            for stage in stage_counts(study, ds, seed):
                _log.info(
                    "seed %d %s n=%d label=%s", seed, stage.stage, stage.n, stage.label_counts
                )
        return 0

    runs = tuple(args.runs.split(",")) if args.runs else study.run_ids()
    for path in run_study(study, ds, runs, args.out_dir, root):
        _log.info("log: %s", path)
    return 0
