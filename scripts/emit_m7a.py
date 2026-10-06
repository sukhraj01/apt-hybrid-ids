"""M7a: regenerate every table, figure and gate CSV from the committed logs (DEV-34), one command.

  python scripts/emit_m7a.py            # results/tables, results/figures, results/analysis/m7a_*

Reads `results/logs/` and `RESULTS.md` only; no number is typed anywhere. The tables step verifies
the provenance of every cell first and stops on a mismatch. Exit 4 when the curve sanity gate
reports a MISMATCH (the CSVs are still written).
"""

from __future__ import annotations

import sys
from pathlib import Path

from apt_ids.bench.emit import emit_all
from apt_ids.util.logging import configure_logging, get_logger

ROOT = Path(__file__).resolve().parent.parent
_log = get_logger("emit_m7a")


def main() -> int:
    configure_logging("INFO")
    verdicts = emit_all(ROOT)
    for v in verdicts:
        _log.info("gate %s", v)
    return 4 if any(v.endswith("MISMATCH") for v in verdicts) else 0


if __name__ == "__main__":
    sys.exit(main())
