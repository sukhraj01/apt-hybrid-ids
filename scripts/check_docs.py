"""M8: verify the write-up documents (docs/DEVIATIONS.md DEV-37 item 4).

  python scripts/check_docs.py

Checks, over README.md, REPRODUCING.md, docs/FINDINGS.md, docs/AUTHORSHIP.md, docs/OPEN_ITEMS.md
and docs/report/: generated blocks equal a fresh render; every hand-typed number is small, a year,
or in a snippet of docs/doc_claims.csv that its source file confirms; relative links, anchors and
named repository paths resolve; the LaTeX skeleton's inputs, figures, citations and references
resolve; no e-mail address, tokenised URL or home-directory path. Exit 0 only when everything
passes. Rows of the registry whose rule is `none` are listed as not machine-checked, never hidden.
Logic lives in `apt_ids.bench.docs_check`.
"""

from __future__ import annotations

import sys
from pathlib import Path

from apt_ids.bench.docs_check import run_all

ROOT = Path(__file__).resolve().parent.parent
DOCUMENTS = (
    "README.md",
    "REPRODUCING.md",
    "docs/FINDINGS.md",
    "docs/AUTHORSHIP.md",
    "docs/OPEN_ITEMS.md",
)


def main() -> int:
    rep = run_all(ROOT, DOCUMENTS)
    for issue in rep.issues:
        sys.stderr.write(f"{issue}\n")
    sys.stdout.write(
        f"{len(DOCUMENTS)} documents: {rep.n_blocks} generated blocks, "
        f"{rep.n_claims} registry claims "
        f"({len(rep.unchecked_claims)} not machine-checked), {rep.n_links} relative links, "
        f"{rep.n_paths} named paths, {len(rep.issues)} issues\n"
    )
    for c in rep.unchecked_claims:
        sys.stdout.write(f"not machine-checked: {c.doc}: {c.snippet!r} ({c.source})\n")
    return 0 if rep.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
