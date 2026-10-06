"""The M6b runner behind ``scripts/run_m6b.py`` (docs/DEVIATIONS.md DEV-33 item 10).

Loads the analysis YAML and the dataset's frozen M5 study, then runs the requested units
``(fold seed, variant)`` through ``bench/ablation.py`` and writes one ``m6b_*.json`` log per unit.
A model run requires a clean git tree and enough free disk (``bench/guard.py``); ``--counts-only``
runs the plan of each unit (stage counts, synthetic counts, fold sizes; no model, no metric) and
writes nothing. It holds no pipeline logic.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, cast

from apt_ids.bench.ablation import (
    VARIANTS,
    AnalysisSpec,
    UnitResult,
    Variant,
    load_analysis_spec,
    run_unit,
    write_unit_log,
)
from apt_ids.bench.guard import (
    DEFAULT_MIN_FREE_GIB,
    DirtyTreeError,
    DiskSpaceError,
    check_free_space,
    require_clean_tree,
)
from apt_ids.bench.loaders import load_study_dataset
from apt_ids.bench.runlog import git_info
from apt_ids.bench.study import load_study_config
from apt_ids.util.config import ConfigError
from apt_ids.util.environment import environment_info
from apt_ids.util.logging import configure_logging, get_logger

_log = get_logger("run_m6b")


def _m5_paper_log(root: Path, dataset: str, seed: int) -> dict[str, Any] | None:
    """The committed M5 ``paper_mode`` log of ``(dataset, seed)``, if there is one."""
    for path in sorted(
        (root / "results" / "logs").glob(f"run_{dataset}_paper_paper_seed{seed}_*.json")
    ):
        return cast(dict[str, Any], json.loads(path.read_text("utf-8")))
    return None


def _log_counts(result: UnitResult, root: Path) -> None:
    """Log the plan of one unit and compare the full-frame resample with the M5 paper_mode log."""
    tag = f"{result.dataset} s{result.seed} {result.variant}"
    for stage in result.stages:
        _log.info("%s %s n=%d label=%s", tag, stage.stage, stage.n, stage.label_counts)
    _log.info("%s S2 feature columns: %d", tag, len(result.s2_columns))
    _log.info("%s resample %s", tag, result.resample)
    m5 = _m5_paper_log(root, result.dataset, result.seed)
    if m5 is not None and result.resample is not None and result.variant == "main":
        s3 = next(s for s in m5["stages"] if s["stage"] == "S3")
        bal = m5["folds"][0]["balance"]
        res = result.resample
        pairs = (
            ("S3 n", res["n_final"], s3["n"]),
            ("synthetic", res["synthetic_created"], bal["synthetic"]),
            ("links", res["tomek_links"], bal["tomek_links_removed"]),
        )
        same = all(a == b for _, a, b in pairs)
        shown = ", ".join(f"{name} {a} vs {b}" for name, a, b in pairs)
        _log.info(
            "%s vs M5 paper-s%d: %s -> %s", tag, result.seed, shown, "MATCH" if same else "MISMATCH"
        )
    for fold in result.folds:
        _log.info(
            "%s fold %d: real test %s P %s leak %s",
            tag,
            fold.fold,
            fold.real_test_counts,
            fold.p_counts,
            fold.leak,
        )


def main(argv: list[str] | None, *, root: Path, description: str) -> int:
    """Run (part of) the M6b analysis for one dataset; ``root`` is the repository root."""
    parser = argparse.ArgumentParser(
        description=description, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--config", type=Path, default=root / "configs" / "m6b_analysis.yaml")
    parser.add_argument("--dataset", required=True, help="one dataset of the analysis config")
    parser.add_argument("--data-dir", type=Path, default=None, help="override dataset.raw_dir")
    parser.add_argument("--out-dir", type=Path, default=root / "results" / "logs")
    parser.add_argument("--seeds", default=None, help="comma-separated fold seeds (default: all)")
    parser.add_argument("--variants", default=None, help="main,ablation (default: all possible)")
    parser.add_argument("--counts-only", action="store_true", help="plan counts only, no model")
    parser.add_argument("--min-free-gib", type=float, default=DEFAULT_MIN_FREE_GIB)
    parser.add_argument(
        "--allow-dirty", action="store_true", help="plumbing checks only; never enters RESULTS.md"
    )
    args = parser.parse_args(argv)

    configure_logging("INFO")
    spec: AnalysisSpec = load_analysis_spec(args.config, root)
    if args.dataset not in spec.datasets:
        raise ConfigError(f"--dataset {args.dataset!r}: analysis has {list(spec.datasets)}")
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

    seeds = tuple(int(s) for s in args.seeds.split(",")) if args.seeds else spec.fold_seeds
    unknown_seeds = [s for s in seeds if s not in spec.fold_seeds]
    if unknown_seeds:
        raise ConfigError(f"--seeds {unknown_seeds}: the analysis fixes {list(spec.fold_seeds)}")
    has_port = spec.datasets[args.dataset].port_column is not None
    wanted = tuple(args.variants.split(",")) if args.variants else VARIANTS
    bad = [v for v in wanted if v not in VARIANTS]
    if bad:
        raise ConfigError(f"--variants {bad}: known {list(VARIANTS)}")
    variants = tuple(cast(Variant, v) for v in wanted)
    if not has_port and "ablation" in variants:
        _log.info("%s has no port column in the model matrix: ablation not run", args.dataset)
        variants = tuple(v for v in variants if v != "ablation")

    study = load_study_config(spec.datasets[args.dataset].study)
    raw_dir = args.data_dir or (root / study.dataset.raw_dir)
    ds = load_study_dataset(study, raw_dir, seeds)
    env = environment_info()
    git = git_info(root)  # read once: the logs written below must not make later logs dirty
    for seed in seeds:
        for variant in variants:
            _log.info("unit %s %s seed %d starting", args.dataset, variant, seed)
            result = run_unit(
                ds, study.pipeline, spec, args.dataset, variant, seed, counts_only=args.counts_only
            )
            if args.counts_only:
                _log_counts(result, root)
            else:
                _log.info("log: %s", write_unit_log(result, args.out_dir, env, git))
    return 0
