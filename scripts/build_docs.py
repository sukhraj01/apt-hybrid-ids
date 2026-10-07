"""M8: regenerate the generated blocks of the write-up documents (docs/DEVIATIONS.md DEV-37).

  python scripts/build_docs.py            # rewrite every ``<!-- GEN:... -->`` region in place
  python scripts/build_docs.py --check    # write nothing; exit 1 when any region is stale

Reads committed result files, run logs, ``RESULTS.md`` and ``git ls-tree`` only; no number is typed
anywhere. Logic lives in ``apt_ids.bench.docs_blocks``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from apt_ids.bench.docs_blocks import find_blocks, replace_blocks, stale_blocks

ROOT = Path(__file__).resolve().parent.parent
DOCUMENTS = (
    "README.md",
    "REPRODUCING.md",
    "docs/FINDINGS.md",
    "docs/AUTHORSHIP.md",
    "docs/OPEN_ITEMS.md",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if stale")
    args = parser.parse_args(argv)
    status = 0
    for rel in DOCUMENTS:
        path = ROOT / rel
        if not path.exists():
            continue
        text = path.read_text("utf-8")
        n = len(find_blocks(text))
        if args.check:
            stale = stale_blocks(text, ROOT)
            for name in stale:
                sys.stderr.write(f"{rel}: stale block {name}\n")
            status |= 1 if stale else 0
            continue
        new = replace_blocks(text, ROOT)
        if new != text:
            path.write_text(new, "utf-8")
        sys.stdout.write(f"{rel}: {n} generated blocks{' (rewritten)' if new != text else ''}\n")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
