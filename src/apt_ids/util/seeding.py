"""Process-wide seeding. The paper gives no seed (docs/PAPER_NOTES.md §3 [GAP]); ours is the
only one that exists and must be recorded in every run log."""

from __future__ import annotations

import random

import numpy as np


def set_seed(seed: int) -> None:
    """Seed Python's ``random`` and NumPy's legacy global generator.

    Raises ``ValueError`` unless ``seed`` is an int >= 0 (``bool`` is rejected).

    This does **not** set ``PYTHONHASHSEED``: assigning it inside a running interpreter has no
    effect on that interpreter's string hashing; it must be set before launch. Code that needs
    determinism must therefore not depend on ``set``/``dict``-of-str iteration order.

    The deep-learning backend's seeding hook is added at M6, when that backend is introduced.
    Estimators should still take an explicit ``random_state``; this is only the global fallback.
    """
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError(f"seed must be an int >= 0, got {seed!r}")
    random.seed(seed)
    np.random.seed(seed)
