"""Summarise the NSL-KDD run logs: RESULTS.md lines and the gap-summary table (DEV-29).

Reads `results/logs/run_nsl_kdd_*.json` (written by `scripts/run_nsl_kdd.py`) and the
`paper_reported` Table 9 rows already in `RESULTS.md`. It prints the table and the lines; with
`--append-results` it appends the `measured` lines to `RESULTS.md` (append-only, under a header).
It recomputes no metric and writes nothing else.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from apt_ids.bench.report import (
    gap_rows,
    gap_table_markdown,
    load_logs,
    paper_reported,
    results_lines,
)
from apt_ids.util.logging import configure_logging, get_logger

ROOT = Path(__file__).resolve().parent.parent
_log = get_logger("report_nsl_kdd")
HEADER = "\n## Measured — NSL-KDD, M5 first end-to-end run (session 22, DEV-29)\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--logs", type=Path, default=ROOT / "results" / "logs")
    parser.add_argument("--results", type=Path, default=ROOT / "RESULTS.md")
    parser.add_argument("--date", required=True, help="date for the RESULTS.md lines (YYYY-MM-DD)")
    parser.add_argument("--append-results", action="store_true")
    args = parser.parse_args(argv)

    configure_logging("INFO")
    logs = load_logs(args.logs, "nsl_kdd")
    if not logs:
        _log.error("no run_nsl_kdd_*.json in %s", args.logs)
        return 1
    lines = results_lines(logs, "nsl-kdd", args.date)
    table = gap_table_markdown(gap_rows(logs, paper_reported(args.results, "nsl-kdd")))
    sys.stdout.write(table + "\n\n")
    if args.append_results:
        with open(args.results, "a", encoding="utf-8") as fh:
            fh.write(HEADER + "\n```\n" + "\n".join(lines) + "\n```\n")
        _log.info("appended %d lines to %s", len(lines), args.results)
    else:
        sys.stdout.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
