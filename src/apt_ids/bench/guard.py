"""The run guard: a measured run must come from a committed tree (docs/DEVIATIONS.md DEV-30).

A run log records ``git.commit`` and ``git.dirty``; a number from a dirty tree cannot be traced to
code. The runner therefore refuses to start unless ``git status --porcelain`` is empty. The
explicit escape hatch (``--allow-dirty``) exists for plumbing checks only, and ``bench/report.py``
refuses to turn any log whose ``git.dirty`` is not ``False`` into a ``RESULTS.md`` line.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from apt_ids.bench.runlog import git_info
from apt_ids.util.logging import get_logger

_log = get_logger(__name__)

DEFAULT_MIN_FREE_GIB = 2.0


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


class DiskSpaceError(RuntimeError):
    """The output volume has less free space than the run is allowed to start with."""


def free_gib(path: Path) -> tuple[Path, float]:
    """``(probe, free GiB)`` for the volume of ``path`` (probe = its nearest existing ancestor)."""
    probe = path.resolve()
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    return probe, shutil.disk_usage(probe).free / 2**30


def check_free_space(
    out_dir: Path, min_free_gib: float = DEFAULT_MIN_FREE_GIB, *, enforce: bool = True
) -> float:
    """Log the free space on the output volume; raise :class:`DiskSpaceError` below the minimum.

    The Mac filled up during session 24 and tool output could no longer be written, so a run
    refuses to start (``enforce``) when the volume of ``out_dir`` has less than ``min_free_gib``
    free (docs/DEVIATIONS.md DEV-32). ``enforce=False`` only logs (a run that writes nothing).
    Returns the free GiB.
    """
    if min_free_gib < 0:
        raise ValueError(f"min_free_gib must be >= 0, got {min_free_gib}")
    probe, free = free_gib(out_dir)
    _log.info(
        "free space on the output volume (%s): %.2f GiB; minimum %.2f GiB",
        probe,
        free,
        min_free_gib,
    )
    if enforce and free < min_free_gib:
        raise DiskSpaceError(
            f"refusing to run: {free:.2f} GiB free on the volume of {out_dir} is below the "
            f"minimum {min_free_gib:.2f} GiB (--min-free-gib)"
        )
    return free
