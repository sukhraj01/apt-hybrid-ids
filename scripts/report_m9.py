"""M9 report: CSVs, hypothesis table, figures and RESULTS.md lines from the unit logs (DEV-38).

Reads `results/logs/m9_*.json` (all nine units, verified against `configs/m9_crossday.yaml`),
and the counts-only check `results/logs/m9_counts_check.json`; writes `results/analysis/m9_*.csv`
and `results/figures/m9_fig*.png|json`. `--print-results` prints the RESULTS.md lines (append them
by hand, once). Reads logs only; never touches the data.

  python scripts/report_m9.py
  python scripts/report_m9.py --print-results --date 2026-10-09
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from apt_ids.bench.crossday import load_crossday_spec
from apt_ids.bench.m9_report import build_all, load_units, results_lines
from apt_ids.util.logging import configure_logging, get_logger

ROOT = Path(__file__).resolve().parent.parent
_log = get_logger("report_m9")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs" / "m9_crossday.yaml")
    parser.add_argument("--log-dir", type=Path, default=ROOT / "results" / "logs")
    parser.add_argument("--analysis-dir", type=Path, default=ROOT / "results" / "analysis")
    parser.add_argument("--figure-dir", type=Path, default=ROOT / "results" / "figures")
    parser.add_argument(
        "--counts", type=Path, default=ROOT / "results" / "logs" / "m9_counts_check.json"
    )
    parser.add_argument("--print-results", action="store_true")
    parser.add_argument("--date", default="2026-10-08")
    args = parser.parse_args(argv)
    configure_logging("INFO")
    spec = load_crossday_spec(args.config, ROOT)
    units = load_units(args.log_dir, spec)
    counts = json.loads(args.counts.read_text("utf-8")) if args.counts.is_file() else None
    written = build_all(units, args.analysis_dir, args.figure_dir, counts)
    for name in sorted(written):
        _log.info("wrote %s", written[name])
    if args.print_results:
        for line in results_lines(units, args.date):
            sys.stdout.write(line + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
