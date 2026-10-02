"""``environment_info()``: what a run log records about the machine and the libraries.

Promised by docs/EXPERIMENTS.md (library versions per run; the paper gives none, DEV-29). Reads
versions with ``importlib.metadata`` so nothing heavy is imported here; the PyTorch thread count
is reported only if ``torch`` is already imported (this function must not be what imports it).
The host name is deliberately not recorded.
"""

from __future__ import annotations

import os
import platform
import sys
from importlib import metadata
from typing import Any

KEY_LIBRARIES: tuple[str, ...] = (
    "numpy",
    "scipy",
    "pandas",
    "scikit-learn",
    "imbalanced-learn",
    "xgboost",
    "combo",
    "pyod",
    "torch",
    "apt-ids",
)


THREAD_ENV_VARS: tuple[str, ...] = (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "MKL_NUM_THREADS",
)


def library_versions(names: tuple[str, ...] = KEY_LIBRARIES) -> dict[str, str | None]:
    """Installed version of each distribution, ``None`` if it is not installed."""
    out: dict[str, str | None] = {}
    for name in names:
        try:
            out[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            out[name] = None
    return out


def torch_threads() -> int | None:
    """``torch.get_num_threads()`` if torch is already imported, else ``None``."""
    torch = sys.modules.get("torch")
    if torch is None:
        return None
    return int(torch.get_num_threads())


def environment_info() -> dict[str, Any]:
    """JSON-ready record: Python, platform, CPU count, key library versions, torch threads."""
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "libraries": library_versions(),
        "torch_threads": torch_threads(),
        "thread_env": {name: os.environ.get(name) for name in THREAD_ENV_VARS},
    }
