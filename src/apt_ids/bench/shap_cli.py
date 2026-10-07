"""The SHAP-unit entry point behind ``scripts/run_shap.py`` (docs/DEVIATIONS.md DEV-36).

One dataset per invocation: loads the dataset's frozen M5 study config, builds S0 with its loader
and runs the two units (``paper-s0``, ``honest-U-s0``), writing one ``shap_*.json`` log each. A run
requires a clean git tree and free disk (``bench/guard.py``). Exit 5 if a sanity gate failed (the
logs are still written: a mismatch is reported, never hidden). It holds no pipeline logic.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from apt_ids.bench.guard import (
    DEFAULT_MIN_FREE_GIB,
    DirtyTreeError,
    DiskSpaceError,
    check_free_space,
    require_clean_tree,
)
from apt_ids.bench.loaders import load_study_dataset
from apt_ids.bench.runlog import git_info
from apt_ids.bench.shap_units import SHAP_RUNS, run_shap_unit
from apt_ids.bench.study import load_study_config
from apt_ids.util.environment import environment_info
from apt_ids.util.logging import configure_logging, get_logger

DATASETS = ("nsl_kdd", "unsw_nb15", "cic_ids2017", "cse_cic_ids2018")
_log = get_logger("run_shap")


def shap_log_id(payload: dict[str, Any]) -> str:
    """``shap_<dataset>_<mode>_<arm>_seed<seed>_<first 16 hex of the config hash>``."""
    return (
        f"shap_{payload['dataset']}_{payload['mode']}_{payload['arm']}_seed{payload['seed']}_"
        f"{payload['config_hash'][:16]}"
    )


def write_shap_log(payload: dict[str, Any], out_dir: Path) -> Path:
    """Write ``<out_dir>/<log id>.json`` (sorted keys, no NaN) and return its path."""
    payload = {**payload, "run_id": shap_log_id(payload)}
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{payload['run_id']}.json"
    path.write_text(json.dumps(payload, indent=1, sort_keys=True, allow_nan=False) + "\n", "utf-8")
    _log.info("wrote SHAP log %s", path)
    return path


def main(argv: list[str] | None, *, root: Path, description: str) -> int:
    """Run the SHAP units of one dataset; ``root`` is the repository root."""
    parser = argparse.ArgumentParser(
        description=description, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--dataset", required=True, choices=DATASETS)
    parser.add_argument("--data-dir", type=Path, default=None, help="override dataset.raw_dir")
    parser.add_argument("--out-dir", type=Path, default=root / "results" / "logs")
    parser.add_argument(
        "--logs-dir", type=Path, default=root / "results" / "logs",
        help="the committed run_* logs the sanity gate compares with",
    )  # fmt: skip
    parser.add_argument("--units", default=None, help=f"comma-separated, default {SHAP_RUNS}")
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
    runs = tuple(args.units.split(",")) if args.units else SHAP_RUNS
    raw_dir = args.data_dir or (root / study.dataset.raw_dir)
    ds = load_study_dataset(study, raw_dir, study.seeds_of(runs))
    env, git = environment_info(), git_info(root)
    failed = 0
    for run in runs:
        _log.info("SHAP unit %s starting", run)
        payload = run_shap_unit(study, ds, run, args.logs_dir)
        payload = {**payload, "environment": env, "git": git}
        write_shap_log(payload, args.out_dir)
        if not payload["gate"]["passed"]:
            failed += 1
            _log.error("SANITY GATE FAILED for %s (details in the log)", run)
    return 5 if failed else 0
