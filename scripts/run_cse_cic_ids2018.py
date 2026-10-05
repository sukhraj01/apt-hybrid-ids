"""M5d: the end-to-end run on CSE-CIC-IDS2018, both modes (docs/DEVIATIONS.md DEV-32).

The spec is frozen in the session file 2026-10-05-25 and `configs/cse_cic_ids2018_m5.yaml`; this
docstring is completed in the freeze commit, before any real-data number.

  python scripts/run_cse_cic_ids2018.py --runs paper-s0 --out-dir ~/runs/paper-s0
  python scripts/run_cse_cic_ids2018.py --stages-only
"""

from __future__ import annotations

import sys
from pathlib import Path

from apt_ids.bench.cli import main as run_main

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    return run_main(
        argv,
        root=ROOT,
        default_config=ROOT / "configs" / "cse_cic_ids2018_m5.yaml",
        description=__doc__ or "",
    )


if __name__ == "__main__":
    sys.exit(main())
