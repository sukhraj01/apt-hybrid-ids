"""Stratified sampling with an explicit rounding rule and seed-independent counts."""

from __future__ import annotations

import hashlib
import math
from collections.abc import Callable, Hashable, Iterator, Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal
from typing import Literal

import numpy as np
import pandas as pd

from apt_ids.data.contract import LoaderError
from apt_ids.util.logging import get_logger
from apt_ids.util.seeding import set_seed
from apt_ids.util.serialization import canonical_json

_log = get_logger(__name__)


Rounding = Literal["half_up", "half_even"]
_ROUNDINGS = {"half_up": ROUND_HALF_UP, "half_even": ROUND_HALF_EVEN}


@dataclass(frozen=True)
class StratifiedSample:
    """The sampled rows plus what the call decided: per-cell counts and dropped cells.

    Without ``within`` the keys are class labels; with ``within`` they are ``(group, class)``.
    """

    frame: pd.DataFrame
    counts: dict[Hashable, int]
    dropped: tuple[Hashable, ...]


def round_half_up(frac: float, n: int) -> int:
    """Return ``floor(frac * n + 1/2)`` computed in exact decimal arithmetic.

    The rule is round-half-up, **not** Python's round-half-to-even. ``frac`` is taken as its
    shortest decimal ``repr`` (0.4 means exactly 4/10), so binary float error cannot move a
    value across a .5 boundary. Documented in DEV-18.
    """
    if n < 0:
        raise LoaderError(f"n must be >= 0, got {n}")
    exact = Decimal(repr(float(frac))) * n
    return math.floor(exact + Decimal("0.5"))


def round_count(frac: float, n: int, rounding: Rounding = "half_up") -> int:
    """Return ``round(frac * n)`` under ``rounding``, in exact decimal arithmetic.

    ``"half_up"`` is :func:`round_half_up`; ``"half_even"`` rounds an exact .5 tie to the even
    integer. Both read ``frac`` as its shortest decimal ``repr``, so there is no float noise.
    """
    if rounding not in _ROUNDINGS:
        raise LoaderError(f"rounding must be one of {sorted(_ROUNDINGS)}, got {rounding!r}")
    if n < 0:
        raise LoaderError(f"n must be >= 0, got {n}")
    exact = Decimal(repr(float(frac))) * n
    return int(exact.quantize(Decimal(1), rounding=_ROUNDINGS[rounding]))


_SELECTION_TAG = "apt_ids.select_cell_positions.v1"
_DROPPED_SHOWN = 5


def select_cell_positions(
    seed: int, group: Hashable | None, cls: Hashable, n_cell: int, k: int
) -> np.ndarray:
    """Return the sorted positions of ``k`` of the ``n_cell`` rows of one (group, class) cell.

    The positions index the cell's own rows in original row order (0 .. ``n_cell`` - 1) and are
    chosen without replacement by a numpy ``Generator`` seeded from the SHA-256 of a canonical
    byte string of ``(seed, group, cls)`` (``util.serialization.canonical_json``; ``group`` is
    ``None`` for a global, not per-file, cell; ``group`` and ``cls`` enter as ``str``). The choice
    depends on nothing else: not on how many other cells there are, not on the order they are
    visited, not on Python's randomised ``hash()``. Both :func:`stratified_sample` and the streaming
    samplers use this one rule, which is why they return identical rows (DEV-18 Amendment 3).
    """
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise LoaderError(f"seed must be an int >= 0, got {seed!r}")
    if not 0 <= k <= n_cell:
        raise LoaderError(f"cannot choose k={k} rows from a cell of {n_cell}")
    if k == 0:
        return np.empty(0, dtype=np.int64)
    key = canonical_json([_SELECTION_TAG, seed, None if group is None else str(group), str(cls)])
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    rng = np.random.default_rng(int.from_bytes(digest, "big"))
    return np.sort(rng.choice(n_cell, size=k, replace=False)).astype(np.int64)


def _log_dropped(who: str, dropped: Sequence[Hashable]) -> None:
    """One INFO message per call: how many cells rounded to 0 rows, and the first few."""
    if dropped:
        _log.info(
            "%s dropped %d cell(s) that round to 0 rows; first %d: %s",
            who,
            len(dropped),
            min(len(dropped), _DROPPED_SHOWN),
            list(dropped[:_DROPPED_SHOWN]),
        )


def stratified_sample(
    frame: pd.DataFrame,
    by: str,
    frac: float,
    seed: int,
    *,
    within: str | None = None,
    rounding: Rounding = "half_up",
) -> StratifiedSample:
    """Take exactly ``round(frac * n)`` rows of every class of ``frame[by]``.

    Implements paper §3.2's per-class subsampling (``frac`` per class; Fig. 1 "Data Sampling").
    Rows are drawn without replacement. With ``within=None`` ``n`` is the class size. With
    ``within=col`` the count is computed separately for each ``(group, class)`` cell, where the
    group is the value of ``frame[within]`` (e.g. ``source_file``), and the chosen rows of all
    cells are concatenated in original row order (DEV-18 Amendment, decision 3).

    The counts depend only on ``frac``, the cell sizes and ``rounding``, never on ``seed``; the
    seed only decides *which* rows are chosen, through :func:`select_cell_positions` (one
    independent draw per cell, so the rows chosen in a cell do not depend on any other cell).
    Cells whose count rounds to 0 are dropped and listed in ``dropped`` (as ``(group, class)``
    when ``within`` is set) and logged once per call at INFO. The returned
    rows keep their original order and index labels; ``frame`` is not modified.

    ``rounding`` is ``"half_up"`` (default) or ``"half_even"``, both on exact decimal arithmetic.
    pandas ``DataFrame.sample(frac=)`` rounds with Python ``round()`` (half-even on floats), and
    the paper's implementation is unknown. The two rules coincide at ``frac=0.4`` on NSL-KDD (4n/10
    is never an exact .5, DEV-16 Amendment 3, E2) but ties ARE possible at 0.02 and 0.002
    (CIC-IDS2017, CSE-CIC-IDS2018), so M2c/M2d pre-register both rules.

    Raises :class:`LoaderError` for ``frac`` outside (0, 1], an unknown ``rounding``, and a
    missing or NaN-containing ``by`` or ``within`` column.
    """
    if rounding not in _ROUNDINGS:
        raise LoaderError(f"rounding must be one of {sorted(_ROUNDINGS)}, got {rounding!r}")
    if isinstance(frac, bool) or not isinstance(frac, int | float) or not 0 < frac <= 1:
        raise LoaderError(f"frac must be in (0, 1], got {frac!r}")
    if by not in frame.columns:
        raise LoaderError(f"stratification column {by!r} not in frame")
    keys = frame[by]
    if keys.isna().any():
        raise LoaderError(f"stratification column {by!r} contains missing values")
    if within is not None:
        if within not in frame.columns:
            raise LoaderError(f"within column {within!r} not in frame")
        if frame[within].isna().any():
            raise LoaderError(f"within column {within!r} contains missing values")

    set_seed(seed)  # validates the seed and sets the process-wide fallback state

    chosen: list[np.ndarray] = []
    counts: dict[Hashable, int] = {}
    dropped: list[Hashable] = []
    key_values = keys.to_numpy()
    if within is None:
        cells: list[tuple[Hashable, Hashable | None, Hashable, np.ndarray]] = [
            (cls, None, cls, np.flatnonzero(key_values == cls))
            for cls in sorted(pd.unique(keys), key=str)
        ]
    else:
        group_values = frame[within].to_numpy()
        cells = []
        for grp in sorted(pd.unique(frame[within]), key=str):
            in_group = group_values == grp
            for cls in sorted(pd.unique(keys[in_group]), key=str):
                cells.append(((grp, cls), grp, cls, np.flatnonzero(in_group & (key_values == cls))))
    for cell, group, cls, positions in cells:
        k = round_count(frac, len(positions), rounding)
        if k == 0:
            dropped.append(cell)
            continue
        counts[cell] = k
        chosen.append(positions[select_cell_positions(seed, group, cls, len(positions), k)])
    _log_dropped("stratified_sample", dropped)

    picked = np.sort(np.concatenate(chosen)) if chosen else np.array([], dtype=np.int64)
    return StratifiedSample(frame.iloc[picked].copy(), counts, tuple(dropped))


# ---------------------------------------------------------------------------- streaming sampling

ChunkSource = Callable[[Sequence[str] | None], Iterator[tuple[str, pd.DataFrame]]]
"""A re-iterable source of ``(source_file, chunk)`` pairs, in a fixed order, rows in file order.

Called as ``source(columns)``: ``columns`` restricts the chunks to those columns (the streaming
samplers ask for ``[by]`` in pass 1) and ``None`` means every column. Every call must yield the
same rows in the same order (the samplers read the data twice)."""


@dataclass(frozen=True)
class StreamingSample(StratifiedSample):
    """A :class:`StratifiedSample` plus the size of every cell (the per-cell report).

    ``cell_sizes`` has the same keys as ``counts`` plus the dropped cells, in the order
    ``stratified_sample`` visits them. ``frame`` carries a ``source_file`` category column and the
    original row positions (0-based, across all sources in order) as its index.
    """

    cell_sizes: dict[Hashable, int]


def _stream_sample(
    chunk_source: ChunkSource,
    by: str,
    frac: float,
    seeds: Sequence[int],
    rounding: Rounding,
    per_file: bool,
    source_column: str,
) -> dict[int, StreamingSample]:
    if rounding not in _ROUNDINGS:
        raise LoaderError(f"rounding must be one of {sorted(_ROUNDINGS)}, got {rounding!r}")
    if isinstance(frac, bool) or not isinstance(frac, int | float) or not 0 < frac <= 1:
        raise LoaderError(f"frac must be in (0, 1], got {frac!r}")
    if not seeds:
        raise LoaderError("at least one seed is required")
    for seed in seeds:
        set_seed(seed)  # validates; also sets the process-wide fallback state

    # Pass 1: count rows per (file, class), reading only the label column.
    files: list[str] = []
    sizes: dict[tuple[str, str], int] = {}
    for src, chunk in chunk_source([by]):
        if src not in files:
            files.append(src)
        if chunk[by].isna().any():
            raise LoaderError(f"stratification column {by!r} contains missing values")
        for cls, n in chunk[by].value_counts().items():
            if n:
                sizes[(src, str(cls))] = sizes.get((src, str(cls)), 0) + int(n)
    if not files:
        raise LoaderError("the chunk source yielded no chunks")

    # The cells, in the order stratified_sample visits them, and their counts.
    cell_sizes: dict[Hashable, int] = {}
    parts: dict[Hashable, tuple[str | None, str]] = {}  # cell -> (group, class) of the selection
    if per_file:
        for g, c in sorted(sizes):
            cell_sizes[(g, c)] = sizes[(g, c)]
            parts[(g, c)] = (g, c)
    else:
        totals: dict[str, int] = {}
        for (_, c), n in sizes.items():
            totals[c] = totals.get(c, 0) + n
        for c in sorted(totals):
            cell_sizes[c] = totals[c]
            parts[c] = (None, c)
    ks: dict[Hashable, int] = {
        cell: round_count(frac, n, rounding) for cell, n in cell_sizes.items()
    }
    dropped = tuple(cell for cell, k in ks.items() if k == 0)
    counts = {cell: k for cell, k in ks.items() if k}
    _log_dropped("sample_streaming", dropped)
    selected: dict[int, dict[Hashable, np.ndarray]] = {}
    for seed in seeds:
        selected[seed] = {
            cell: select_cell_positions(seed, *parts[cell], n, ks[cell])
            for cell, n in cell_sizes.items()
            if ks[cell]
        }

    # Pass 2: stream the full chunks with a running per-cell counter; keep only chosen rows.
    seen: dict[Hashable, int] = {}
    offset = 0
    pieces: list[pd.DataFrame] = []
    picked: dict[int, list[np.ndarray]] = {seed: [] for seed in seeds}
    for src, chunk in chunk_source(None):
        if source_column in chunk.columns:
            raise LoaderError(f"chunks already have a {source_column!r} column")
        n_chunk = len(chunk)
        values = chunk[by].to_numpy()
        masks = {seed: np.zeros(n_chunk, dtype=bool) for seed in seeds}
        for cls in pd.unique(values):
            idx = np.flatnonzero(values == cls)
            cell: Hashable = (src, str(cls)) if per_file else str(cls)
            if cell not in cell_sizes:
                raise LoaderError(f"pass 2 met cell {cell!r} that pass 1 did not count")
            pos = seen.get(cell, 0) + np.arange(len(idx))
            seen[cell] = seen.get(cell, 0) + len(idx)
            for seed in seeds:
                sel = selected[seed].get(cell)
                if sel is None:
                    continue
                j = np.minimum(np.searchsorted(sel, pos), len(sel) - 1)
                masks[seed][idx[sel[j] == pos]] = True
        union = np.zeros(n_chunk, dtype=bool)
        for seed in seeds:
            union |= masks[seed]
            picked[seed].append(offset + np.flatnonzero(masks[seed]))
        if union.any():
            piece = chunk.loc[union].copy()
            piece.index = pd.Index(offset + np.flatnonzero(union))
            piece[source_column] = src
            pieces.append(piece)
        elif not pieces:
            pieces.append(chunk.iloc[:0].assign(**{source_column: src}))
        offset += n_chunk
    if seen != cell_sizes:
        raise LoaderError("pass 2 saw different cell sizes than pass 1: the source changed")

    pool = pd.concat(pieces)
    pool[source_column] = pd.Categorical(pool[source_column], categories=files)
    out: dict[int, StreamingSample] = {}
    for seed in seeds:
        gids = np.concatenate(picked[seed]) if picked[seed] else np.empty(0, dtype=np.int64)
        out[seed] = StreamingSample(
            pool.loc[np.sort(gids)].copy(), dict(counts), dropped, dict(cell_sizes)
        )
    return out


def sample_per_file_streaming(
    chunk_source: ChunkSource,
    by: str,
    frac: float,
    seed: int,
    rounding: Rounding = "half_up",
    *,
    source_column: str = "source_file",
) -> StreamingSample:
    """Stream ``chunk_source`` twice and return exactly ``stratified_sample(within="source_file")``.

    Implements paper §3.2's per-file stratified subsampling without holding the data. Pass 1 counts
    rows per ``(file, class)`` reading only ``by``; ``k = round_count(frac, n, rounding)`` per cell
    with the zero-drop rule of :func:`stratified_sample`; pass 2 streams the full chunks, keeps a
    running per-cell counter and retains the rows whose position in their cell is in
    :func:`select_cell_positions`. Memory is bounded by one chunk plus the sample. The returned
    frame holds the chosen rows in source order, indexed by their position in the concatenation,
    with a ``source_file`` category column; it equals ``stratified_sample`` of the concatenated
    frame row for row (property-tested). Raises :class:`LoaderError` on a NaN class, an empty source
    or a source whose two passes disagree.
    """
    return _stream_sample(chunk_source, by, frac, [seed], rounding, True, source_column)[seed]


def sample_global_streaming(
    chunk_source: ChunkSource,
    by: str,
    frac: float,
    seed: int,
    rounding: Rounding = "half_up",
    *,
    source_column: str = "source_file",
) -> StreamingSample:
    """As :func:`sample_per_file_streaming`; a cell is a class over all files (no ``within``)."""
    return _stream_sample(chunk_source, by, frac, [seed], rounding, False, source_column)[seed]


def sample_streaming_seeds(
    chunk_source: ChunkSource,
    by: str,
    frac: float,
    seeds: Sequence[int],
    *,
    per_file: bool = True,
    rounding: Rounding = "half_up",
    source_column: str = "source_file",
) -> dict[int, StreamingSample]:
    """The same two-pass sampler for several seeds in ONE read of the data.

    ``result[seed]`` equals ``sample_per_file_streaming`` (or ``sample_global_streaming``) with that
    seed; memory is one chunk plus the union of the samples. It exists so that a many-seed
    experiment does not read a multi-gigabyte source once per seed.
    """
    return _stream_sample(chunk_source, by, frac, list(seeds), rounding, per_file, source_column)
