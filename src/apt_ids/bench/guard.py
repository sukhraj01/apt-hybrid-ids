"""The run guard: a measured run must come from a committed tree (docs/DEVIATIONS.md DEV-30).

A run log records ``git.commit`` and ``git.dirty``; a number from a dirty tree cannot be traced to
code. The runner therefore refuses to start unless ``git status --porcelain`` is empty. The
explicit escape hatch (``--allow-dirty``) exists for plumbing checks only, and ``bench/report.py``
refuses to turn any log whose ``git.dirty`` is not ``False`` into a ``RESULTS.md`` line.
"""

from __future__ import annotations

from pathlib import Path

from apt_ids.bench.runlog import git_info
from apt_ids.util.logging import get_logger

_log = get_logger(__name__)


class DirtyTreeError(RuntimeError):
    """The working tree is dirty (or its state is unknown) and the caller did not allow it."""


def require_clean_tree(root: Path, allow_dirty: bool = False) -> dict[str, object]:
    """Return ``git_info(root)``; raise :class:`DirtyTreeError` unless the tree is clean.

    An unreadable git state (``dirty`` is ``None``) counts as dirty. With ``allow_dirty`` the
    state is only logged, and the caller must keep the resulting run out of ``RESULTS.md``.
    """
    info = git_info(root)
    if info["dirty"] is False:
        return info
    state = "unknown" if info["dirty"] is None else "dirty"
    if not allow_dirty:
        raise DirtyTreeError(
            f"refusing to run: git tree at {root} is {state}; commit the tooling first "
            "(--allow-dirty is for plumbing checks and its runs never go to RESULTS.md)"
        )
    _log.warning(
        "git tree is %s: running with --allow-dirty; this run must not enter RESULTS.md", state
    )
    return info
