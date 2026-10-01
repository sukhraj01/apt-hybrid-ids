from __future__ import annotations

import random

import numpy as np
import pytest

from apt_ids.util.seeding import set_seed


def _draw() -> tuple[list[float], list[float]]:
    return [random.random() for _ in range(5)], np.random.rand(5).tolist()


def test_same_seed_same_draws() -> None:
    set_seed(7)
    a = _draw()
    set_seed(7)
    assert _draw() == a


def test_different_seeds_differ() -> None:
    set_seed(1)
    a = _draw()
    set_seed(2)
    assert _draw() != a


@pytest.mark.parametrize("bad", [True, False, -1, 1.5, "3"])
def test_invalid_seed_rejected(bad: object) -> None:
    with pytest.raises(ValueError, match="seed"):
        set_seed(bad)  # type: ignore[arg-type]


def test_zero_is_valid() -> None:
    set_seed(0)
