"""The M9 runner behind ``scripts/run_m9.py`` (docs/DEVIATIONS.md DEV-38 item 9).

Loads the frozen YAML, loads and cleans the full CIC-IDS2017 once, then runs the requested units
``(split, seed)`` through ``bench/crossday.py`` and writes one ``m9_*.json`` log per unit. A model
run requires a clean git tree and enough free disk (``bench/guard.py``); ``--counts-only`` loads,
cleans and splits, logs the counts (and writes them to ``--counts-json`` if given) and trains
nothing. It holds no pipeline logic.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from apt_ids.bench.crossday import (
    CrossDaySpec,
    expected_unit_hash,
    frame_counts,
    load_crossday_spec,
    load_frame,
    plan_unit,
    run_unit,
    unit_id,
    write_unit_log,
)
from apt_ids.bench.guard import (
    DEFAULT_MIN_FREE_GIB,
    DirtyTreeError,
    DiskSpaceError,
    check_free_space,
    require_clean_tree,
)
from apt_ids.bench.runlog import git_info
from apt_ids.util.config import ConfigError
from apt_ids.util.environment import environment_info
from apt_ids.util.logging import configure_logging, get_logger

_log = get_logger("run_m9")


def _selection(arg: str | None, allowed: tuple[str, ...] | tuple[int, ...], name: str) -> list[str]:
    if arg is None:
        return [str(a) for a in allowed]
    chosen = [a.strip() for a in arg.split(",") if a.strip()]
    bad = [c for c in chosen if c not in [str(a) for a in allowed]]
    if bad:
        raise ConfigError(f"--{name} {bad}: the design fixes {list(allowed)}")
    return chosen


def main(argv: list[str] | None, *, root: Path, description: str) -> int:
    """Run (part of) the M9 study; ``root`` is the repository root."""
    parser = argparse.ArgumentParser(
        description=description, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--config", type=Path, default=root / "configs" / "m9_crossday.yaml")
    parser.add_argument("--data-dir", type=Path, default=None, help="override dataset.raw_dir")
    parser.add_argument("--out-dir", type=Path, default=root / "results" / "logs")
    parser.add_argument("--splits", default=None, help="comma-separated, default: all")
    parser.add_argument("--seeds", default=None, help="comma-separated model seeds, default: all")
    parser.add_argument("--n-jobs", type=int, default=1, help="threads of RF / XGBoost (recorded)")
    parser.add_argument("--counts-only", action="store_true", help="plan counts only, no model")
    parser.add_argument("--counts-json", type=Path, default=None, help="write the counts here")
    parser.add_argument("--list-units", action="store_true", help="print unit ids and hashes")
    parser.add_argument("--min-free-gib", type=float, default=DEFAULT_MIN_FREE_GIB)
    parser.add_argument("--allow-dirty", action="store_true", help="plumbing only; no RESULTS.md")
    args = parser.parse_args(argv)

    configure_logging("INFO")
    spec: CrossDaySpec = load_crossday_spec(args.config, root)
    splits = _selection(args.splits, spec.splits, "splits")
    seeds = [int(s) for s in _selection(args.seeds, spec.seeds, "seeds")]
    units = [(sp, sd) for sp in splits for sd in seeds]

    if args.list_units:
        for sp, sd in units:
            digest = expected_unit_hash(spec, sp, sd)
            sys.stdout.write(f"{unit_id(sp, sd, digest)} {digest}\n")
        return 0

    if not args.counts_only:
        try:
            require_clean_tree(root, args.allow_dirty)
            check_free_space(args.out_dir, args.min_free_gib)
        except DirtyTreeError as exc:
            _log.error("%s", exc)
            return 2
        except DiskSpaceError as exc:
            _log.error("%s", exc)
            return 3
    else:
        check_free_space(args.out_dir, args.min_free_gib, enforce=False)

    cf = load_frame(spec, args.data_dir)
    fc = frame_counts(cf)
    _log.info("frame: %s", {k: v for k, v in fc.items() if k not in ("per_day_family",)})
    env = environment_info()
    git = git_info(root)  # read once: the logs written below must not make later logs dirty
    counts: dict[str, object] = {"frame": fc, "units": {}, "git": git, "environment": env}
    for sp, sd in units:
        _log.info("unit %s seed %d starting (n_jobs %d)", sp, sd, args.n_jobs)
        result = run_unit(cf, spec, sp, sd, n_jobs=args.n_jobs, counts_only=args.counts_only)
        if args.counts_only:
            plan = plan_unit(cf, spec, sp, sd)
            assert isinstance(counts["units"], dict)
            counts["units"][f"{sp}_seed{sd}"] = {
                **result.counts,
                "n_train": int(plan.fit_idx.size + plan.val_idx.size),
                "config_hash": result.config_hash,
            }
        else:
            _log.info("log: %s", write_unit_log(result, args.out_dir, env, git))
    if args.counts_json is not None:
        args.counts_json.parent.mkdir(parents=True, exist_ok=True)
        args.counts_json.write_text(json.dumps(counts, indent=1, sort_keys=True) + "\n", "utf-8")
    return 0
