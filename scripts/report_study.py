"""Summarise a study's run logs: RESULTS.md lines, gap table, prevalence, wall time (DEV-30).

Reads `results/logs/run_<dataset>_*.json` and the `paper_reported` rows already in `RESULTS.md`.
It REFUSES any log whose `git.dirty` is not false (the run guard's counterpart). It recomputes no
metric. With `--append-results` it appends the `measured` lines to `RESULTS.md` under a header.

  python scripts/report_study.py --dataset unsw_nb15 --date 2026-10-03 [--append-results]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from apt_ids.bench.report import (
    DirtyLogError,
    attack_share_of_test_sets,
    brief_table_markdown,
    gap_rows,
    gap_table_markdown,
    group_logs,
    load_logs,
    mi_rank_of,
    mi_top,
    paper_reported,
    require_clean_logs,
    results_lines,
    surviving_columns,
    wall_seconds,
)
from apt_ids.util.logging import configure_logging, get_logger

ROOT = Path(__file__).resolve().parent.parent
# the dataset's name for the destination-port feature (DEV-08): reported descriptively
PORT_COLUMN = {"cse_cic_ids2018": "Dst Port"}
_log = get_logger("report_study")
# dataset name -> (RESULTS.md slug, header of the appended block)
DATASETS = {
    "cse_cic_ids2018": (
        "cse-cic-ids2018",
        "\n## Measured — CSE-CIC-IDS2018 (Dst Port still in, Protocol one-hot), M5d, DEV-32\n",
    ),
    "cic_ids2017": (
        "cic-ids2017",
        "\n## Measured — CIC-IDS2017 (Destination Port still a feature), M5c, DEV-31\n",
    ),
    "unsw_nb15": (
        "unsw-nb15",
        "\n## Measured — UNSW-NB15 (partition C2, Table 6 NOT reproduced), M5b, DEV-30\n",
    ),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, choices=sorted(DATASETS))
    parser.add_argument("--logs", type=Path, default=ROOT / "results" / "logs")
    parser.add_argument("--results", type=Path, default=ROOT / "RESULTS.md")
    parser.add_argument("--date", required=True, help="date for the RESULTS.md lines (YYYY-MM-DD)")
    parser.add_argument("--append-results", action="store_true")
    args = parser.parse_args(argv)

    configure_logging("INFO")
    slug, header = DATASETS[args.dataset]
    logs = load_logs(args.logs, args.dataset)
    if not logs:
        _log.error("no run_%s_*.json in %s", args.dataset, args.logs)
        return 1
    try:
        require_clean_logs(logs)
    except DirtyLogError as exc:
        _log.error("%s", exc)
        return 2
    rows = gap_rows(logs, paper_reported(args.results, slug))
    lines = results_lines(logs, slug, args.date)
    sys.stdout.write(gap_table_markdown(rows) + "\n\n" + brief_table_markdown(rows) + "\n\n")
    for group, glogs in group_logs(logs).items():
        prev = attack_share_of_test_sets(glogs)
        sys.stdout.write(
            f"test attack share {group}: {'n/a' if prev is None else f'{prev:.4f}'}; "
            f"wall seconds {wall_seconds(glogs)}\n"
        )
    for log in group_logs(logs)["paper"]:
        top = ", ".join(f"{r}. {n} ({v:.4f})" for r, n, v in mi_top(log, 10))
        port = PORT_COLUMN.get(args.dataset, "Destination Port")
        rank = mi_rank_of(log, port)
        sys.stdout.write(
            f"paper_mode seed {log['seed']} MI top-10 (train, after Pearson): {top or 'n/a'}; "
            f"{port} rank {'n/a' if rank is None else f'{rank[0]} of {rank[1]}'}; "
            f"Pearson dropped {log['folds'][0]['features']['pearson_dropped']}"
            + (
                f"; Fwd Header Length kept {surviving_columns(log, 'Fwd Header Length')}"
                if args.dataset == "cic_ids2017"
                else ""
            )
            + (f"; one-hot {log['one_hot']}" if "one_hot" in log else "")
            + "\n"
        )
    if args.append_results:
        with open(args.results, "a", encoding="utf-8") as fh:
            fh.write(header + "\n```\n" + "\n".join(lines) + "\n```\n")
        _log.info("appended %d lines to %s", len(lines), args.results)
    else:
        sys.stdout.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
