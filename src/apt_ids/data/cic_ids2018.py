"""CSE-CIC-IDS2018 loader: the ten processed daily CSVs, streamed in chunks.

Nothing here holds a whole file: :func:`iter_source_chunks` reads ``chunk_rows`` lines at a time
and :func:`load` is only the guarded concatenation of those chunks. Schema, header handling,
canonical class mapping and the streaming contract: docs/DEVIATIONS.md DEV-22.
"""

from __future__ import annotations

import csv
import io
import itertools
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from apt_ids.data.contract import LoadedDataset, LoaderError
from apt_ids.data.sampling import ChunkSource
from apt_ids.util.config import DatasetConfig

# The fixed chronological order of the concatenation (Table 2's order), with the file names as the
# bucket spells them (the Tuesday file is "Thuesday-20-02-2018_...", kept verbatim).
FILES: tuple[str, ...] = (
    "Wednesday-14-02-2018_TrafficForML_CICFlowMeter.csv",
    "Thursday-15-02-2018_TrafficForML_CICFlowMeter.csv",
    "Friday-16-02-2018_TrafficForML_CICFlowMeter.csv",
    "Thuesday-20-02-2018_TrafficForML_CICFlowMeter.csv",
    "Wednesday-21-02-2018_TrafficForML_CICFlowMeter.csv",
    "Thursday-22-02-2018_TrafficForML_CICFlowMeter.csv",
    "Friday-23-02-2018_TrafficForML_CICFlowMeter.csv",
    "Wednesday-28-02-2018_TrafficForML_CICFlowMeter.csv",
    "Thursday-01-03-2018_TrafficForML_CICFlowMeter.csv",
    "Friday-02-03-2018_TrafficForML_CICFlowMeter.csv",
)
STEMS: tuple[str, ...] = tuple(Path(n).stem for n in FILES)

N_COMMON = 80  # columns present in every file: 78 features + Timestamp + Label
N_FEATURES = N_COMMON - 2
TIMESTAMP_COLUMN = "Timestamp"
RAW_LABEL_NAME = "Label"
# Not loaded: present only in the Tuesday file (84 columns), the paper's "02-20-2018.csv" drop.
EXTRA_COLUMNS: tuple[str, ...] = ("Flow ID", "Src IP", "Src Port", "Dst IP")

LABEL_COLUMN = "label"
CATEGORY_COLUMN = "attack_category"
ATTACK_TYPE_COLUMN = "attack_type"
SOURCE_FILE_COLUMN = "source_file"

DEFAULT_CHUNK_ROWS = 200_000
# In-memory bytes per row of the loaded frame: 78 float64 + int64 label + two int8 category codes
# + one int8 source code + one Timestamp string (worst case, a Python str object).
BYTES_PER_ROW = N_FEATURES * 8 + 8 + 2 + 1 + 80
_LOAD_PEAK_FACTOR = 2  # concatenating the chunks briefly holds the pieces and the result

# Raw (stripped) Label -> canonical class in the paper's Table 3 naming. Table 3 spells four
# classes differently from the files: "Infilteration" (the files too), and it calls LOIC-UDP
# "DoS attacks-LOIC-UDP" where the files and Table 2 say "DDOS attack-LOIC-UDP"; Table 3 writes
# "Brute Force-Web" for "Brute Force -Web". Brute Force-XSS and SQL Injection are absent from
# Table 3 (they round to 0); they take Table 2's spelling. Every mapping is listed in DEV-22.
LABEL_TO_CATEGORY: dict[str, str] = {
    "Benign": "Benign",
    "DDOS attack-HOIC": "DDOS attack-HOIC",
    "DDoS attacks-LOIC-HTTP": "DDoS attacks-LOIC-HTTP",
    "DoS attacks-Hulk": "DoS attacks-Hulk",
    "Bot": "Bot",
    "FTP-BruteForce": "FTP-BruteForce",
    "SSH-Bruteforce": "SSH-Bruteforce",
    "Infilteration": "Infilteration",
    "DoS attacks-SlowHTTPTest": "DoS attacks-SlowHTTPTest",
    "DoS attacks-GoldenEye": "DoS attacks-GoldenEye",
    "DoS attacks-Slowloris": "DoS attacks-Slowloris",
    "DDOS attack-LOIC-UDP": "DoS attacks-LOIC-UDP",
    "Brute Force -Web": "Brute Force-Web",
    "Brute Force -XSS": "Brute Force-XSS",
    "SQL Injection": "SQL Injection",
}
RAW_LABELS: tuple[str, ...] = tuple(LABEL_TO_CATEGORY)
CATEGORIES: tuple[str, ...] = tuple(dict.fromkeys(LABEL_TO_CATEGORY.values()))
BENIGN_CATEGORY = "Benign"
_RAW_INDEX = pd.Index(RAW_LABELS)
_CATEGORY_INDEX = pd.Index(CATEGORIES)
_STEM_INDEX = pd.Index(STEMS)
_BENIGN_CODE = RAW_LABELS.index(BENIGN_CATEGORY)
_CATEGORY_CODE_OF_RAW = np.array([CATEGORIES.index(LABEL_TO_CATEGORY[r]) for r in RAW_LABELS])


@dataclass(frozen=True)
class FileHeader:
    """One file's header and how it maps onto the common schema (DEV-22)."""

    stem: str
    original: tuple[str, ...]
    stripped: tuple[str, ...]
    dropped: tuple[str, ...]  # stripped names not in the common schema (not loaded)
    reordered: bool  # the common columns appear in a different order than in the first file


@dataclass(frozen=True)
class Schema:
    """The common schema: columns present in every file, in the first file's order."""

    columns: tuple[str, ...]  # N_COMMON names, including Timestamp and Label
    headers: dict[str, FileHeader]

    @property
    def features(self) -> tuple[str, ...]:
        return tuple(c for c in self.columns if c not in (TIMESTAMP_COLUMN, RAW_LABEL_NAME))


@dataclass
class StreamStats:
    """Per-file counts filled in while :func:`iter_source_chunks` runs (complete at exhaustion)."""

    rows: dict[str, int] = field(default_factory=dict)  # data rows yielded
    header_artifacts: dict[str, int] = field(default_factory=dict)  # repeated header lines dropped


def _read_header_line(path: Path) -> bytes:
    try:
        with open(path, "rb") as fh:
            return fh.readline().rstrip(b"\r\n")
    except OSError as exc:
        raise LoaderError(f"{path}: cannot read: {exc}") from exc


def read_schema(base: Path) -> Schema:
    """Read the ten headers and resolve the common schema (names stripped of whitespace only).

    S0's columns are those present in every file, matched by stripped name, in the first file's
    order; a file whose common columns come in another order is matched by name (``reordered``).
    The only columns allowed to be left out are :data:`EXTRA_COLUMNS`; any other mismatch, a
    duplicated name, a missing file or a schema that is not :data:`N_COMMON` wide raises
    :class:`LoaderError`.
    """
    parsed: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {}
    for name in FILES:
        path = base / name
        if not path.is_file():
            raise LoaderError(f"missing CSE-CIC-IDS2018 file: {path}")
        line = _read_header_line(path)
        try:
            original = tuple(next(csv.reader([line.decode("utf-8")]), []))
        except UnicodeDecodeError as exc:
            raise LoaderError(f"{path}: header is not valid UTF-8: {exc}") from exc
        stripped = tuple(x.strip() for x in original)
        if len(set(stripped)) != len(stripped):
            raise LoaderError(f"{path}: duplicated column names in the header")
        parsed[Path(name).stem] = (original, stripped)
    first = parsed[STEMS[0]][1]
    common = tuple(c for c in first if all(c in s for _, s in parsed.values()))
    if len(common) != N_COMMON or TIMESTAMP_COLUMN not in common or RAW_LABEL_NAME not in common:
        raise LoaderError(
            f"expected {N_COMMON} common columns incl. {TIMESTAMP_COLUMN!r} and "
            f"{RAW_LABEL_NAME!r}, found {len(common)}"
        )
    headers: dict[str, FileHeader] = {}
    for stem, (original, stripped) in parsed.items():
        dropped = tuple(c for c in stripped if c not in common)
        unexpected = [c for c in dropped if c not in EXTRA_COLUMNS]
        if unexpected:
            raise LoaderError(f"{stem}: unexpected columns not present in every file: {unexpected}")
        in_file_order = tuple(c for c in stripped if c in common)
        headers[stem] = FileHeader(stem, original, stripped, dropped, in_file_order != common)
    return Schema(common, headers)


def _raw_columns_needed(schema: Schema, columns: Sequence[str] | None) -> list[str]:
    """The stripped file columns that must be parsed to produce the requested S0 columns."""
    if columns is None:
        return list(schema.columns)
    derived = {ATTACK_TYPE_COLUMN, CATEGORY_COLUMN, LABEL_COLUMN}
    known = {*schema.features, TIMESTAMP_COLUMN, *derived}
    unknown = [c for c in columns if c not in known]
    if unknown:
        raise LoaderError(f"unknown column(s) requested: {unknown}")
    need = {c for c in columns if c not in derived}
    if derived & set(columns):
        need.add(RAW_LABEL_NAME)
    return [c for c in schema.columns if c in need]


def _label_frame(raw_label: pd.Series, who: str) -> tuple[np.ndarray, pd.Series]:
    """Codes into :data:`RAW_LABELS` for stripped labels; unknown or missing labels raise."""
    if raw_label.isna().any():
        raise LoaderError(f"{who}: missing Label value")
    stripped = raw_label.str.strip()
    codes = _RAW_INDEX.get_indexer(pd.Index(stripped))
    if (codes < 0).any():
        bad = sorted(stripped[codes < 0].unique())[:5]
        raise LoaderError(f"{who}: unknown CSE-CIC-IDS2018 label(s): {bad!r}")
    return codes, stripped


def _to_frame(
    raw: pd.DataFrame, schema: Schema, columns: Sequence[str] | None, who: str
) -> pd.DataFrame:
    """Parsed file columns -> the S0 schema (without ``source_file``), requested columns only."""
    want = (
        list(columns)
        if columns is not None
        else [
            *schema.features,
            TIMESTAMP_COLUMN,
            ATTACK_TYPE_COLUMN,
            CATEGORY_COLUMN,
            LABEL_COLUMN,
        ]
    )
    out: dict[str, object] = {}
    codes: np.ndarray | None = None
    for name in want:
        if name in (ATTACK_TYPE_COLUMN, CATEGORY_COLUMN, LABEL_COLUMN):
            if codes is None:
                codes, _ = _label_frame(raw[RAW_LABEL_NAME], who)
            if name == ATTACK_TYPE_COLUMN:
                out[name] = pd.Categorical.from_codes(codes, categories=_RAW_INDEX)
            elif name == CATEGORY_COLUMN:
                out[name] = pd.Categorical.from_codes(
                    _CATEGORY_CODE_OF_RAW[codes], categories=_CATEGORY_INDEX
                )
            else:
                out[name] = (codes != _BENIGN_CODE).astype(np.int64)
        else:
            out[name] = raw[name].to_numpy() if name != TIMESTAMP_COLUMN else raw[name]
    return pd.DataFrame(out)


def iter_source_chunks(
    config: DatasetConfig,
    chunk_rows: int = DEFAULT_CHUNK_ROWS,
    *,
    columns: Sequence[str] | None = None,
    stats: StreamStats | None = None,
) -> Iterator[tuple[str, pd.DataFrame]]:
    """Yield ``(source_file, chunk)`` over the ten files in :data:`FILES` order.

    Chunks hold at most ``chunk_rows`` rows.

    ``source_file`` is the on-disk file stem. Rows come in file order; the chunks of a file are
    consecutive and the last one may be shorter, so concatenating all chunks gives S0. Lines that
    equal the file's header line (repeated header artifacts) are dropped and counted into ``stats``.
    Each chunk has the S0 columns without ``source_file``: the 78 features (float64, ``NaN`` and
    +-``inf`` kept, parsed with ``float_precision="round_trip"``), ``Timestamp`` (string),
    ``attack_type`` (category over the raw labels), ``attack_category`` (category over the
    canonical classes), ``label`` (int64, 0 = Benign). ``columns`` restricts the chunk to those S0
    names and parses only the file columns they need (``["attack_category"]`` reads the Label
    column alone). Memory is one chunk. Raises :class:`LoaderError` for a record that does not
    have the header's width, an unparsable number or an unknown label, naming file and line.
    """
    if not isinstance(chunk_rows, int) or isinstance(chunk_rows, bool) or chunk_rows < 1:
        raise LoaderError(f"chunk_rows must be an int >= 1, got {chunk_rows!r}")
    base = config.raw_dir
    schema = read_schema(base)
    for name in FILES:
        stem = Path(name).stem
        header = schema.headers[stem]
        need = _raw_columns_needed(schema, columns)
        dtypes: dict[str, type] = {c: np.float64 for c in need if c in schema.features}
        for c in (TIMESTAMP_COLUMN, RAW_LABEL_NAME):
            if c in need:
                dtypes[c] = str
        path = base / name
        header_line = _read_header_line(path)
        artifact_lines = {header_line, header_line + b"\n", header_line + b"\r\n"}
        last_comma = len(header.original) - 1
        rows = artifacts = 0
        lineno = 1
        try:
            fh = open(path, "rb")  # noqa: SIM115 - closed in the finally below
        except OSError as exc:
            raise LoaderError(f"{path}: cannot read: {exc}") from exc
        try:
            fh.readline()
            while True:
                lines = list(itertools.islice(fh, chunk_rows))
                if not lines:
                    break
                kept: list[bytes] = []
                for i, line in enumerate(lines):
                    if line in artifact_lines:
                        artifacts += 1
                        continue
                    if line.count(b",") != last_comma:
                        raise LoaderError(
                            f"{path}: line {lineno + 1 + i}: expected {last_comma + 1} fields"
                        )
                    kept.append(line)
                lineno += len(lines)
                if not kept:
                    continue
                try:
                    raw = pd.read_csv(
                        io.BytesIO(b"".join(kept)),
                        header=None,
                        names=list(header.stripped),
                        usecols=need,
                        dtype=dtypes,
                        float_precision="round_trip",
                        encoding="utf-8",
                    )
                except (UnicodeDecodeError, ValueError, pd.errors.ParserError) as exc:
                    raise LoaderError(
                        f"{path}: lines {lineno - len(lines) + 1}-{lineno}: cannot parse: {exc}"
                    ) from exc
                if len(raw) != len(kept):
                    raise LoaderError(f"{path}: parsed {len(raw)} rows from {len(kept)} records")
                rows += len(raw)
                yield stem, _to_frame(raw, schema, columns, f"{path.name}")
        finally:
            fh.close()
            if stats is not None:
                stats.rows[stem] = rows
                stats.header_artifacts[stem] = artifacts


def chunk_source(
    config: DatasetConfig,
    chunk_rows: int = DEFAULT_CHUNK_ROWS,
    stats: StreamStats | None = None,
) -> ChunkSource:
    """The files as a re-iterable :data:`~apt_ids.data.sampling.ChunkSource` for the samplers.

    Each call to the returned function starts a fresh pass; ``stats`` (if given) is overwritten
    per file by every pass, so inspect it after a pass has finished.
    """

    def source(columns: Sequence[str] | None) -> Iterator[tuple[str, pd.DataFrame]]:
        return iter_source_chunks(config, chunk_rows, columns=columns, stats=stats)

    return source


def estimate_load_bytes(config: DatasetConfig) -> tuple[int, int]:
    """Estimate ``(rows, peak bytes)`` of :func:`load` from file sizes and the first 2,000 lines.

    Rows per file = size / mean data-line length of that file's first 2,000 data lines. Peak bytes
    = rows x :data:`BYTES_PER_ROW` x 2 (the chunks and their concatenation coexist). An estimate:
    its only job is to stop :func:`load` before it can exhaust memory.
    """
    rows = 0
    for name in FILES:
        path = config.raw_dir / name
        try:
            size = path.stat().st_size
            with open(path, "rb") as fh:
                header_len = len(fh.readline())
                sample = list(itertools.islice(fh, 2000))
        except OSError as exc:
            raise LoaderError(f"{path}: cannot read: {exc}") from exc
        if sample:
            rows += round((size - header_len) / (sum(len(x) for x in sample) / len(sample)))
    return rows, rows * BYTES_PER_ROW * _LOAD_PEAK_FACTOR


def load(config: DatasetConfig, seed: int) -> LoadedDataset:
    """Load all ten files into one frame: stage S0, GUARDED by ``config.max_memory_gib``.

    Plain concatenation of :func:`iter_source_chunks` in :data:`FILES` order; no row is filtered
    except the repeated header artifacts, and no value is cleaned (``NaN`` and +-``inf`` stay; the
    78 features are float64, which holds every integer in the files exactly). ``Timestamp`` (a
    string) and ``source_file`` (category, the file stems) are in ``metadata_columns``.
    ``attack_type`` is the stripped raw Label, ``attack_category`` the canonical class
    (:data:`LABEL_TO_CATEGORY`, unknown labels raise), ``label`` 0 for Benign and 1 otherwise.

    The full dataset is about 16.2 million rows, far more than fits in memory on the dev box. If
    :func:`estimate_load_bytes` exceeds ``config.max_memory_gib`` this raises :class:`LoaderError`
    with the estimate and a pointer to the streaming sampler instead of loading. Sampling (S1) is
    never done here: ``config.sample_frac`` is deliberately ignored (DEV-18 Amendment 2); ``seed``
    is accepted for the shared loader signature and unused.
    """
    rows_est, peak = estimate_load_bytes(config)
    if peak > config.max_memory_gib * 2**30:
        raise LoaderError(
            f"load() would need about {peak / 2**30:.2f} GiB (about {rows_est:,} rows x "
            f"{BYTES_PER_ROW} B x {_LOAD_PEAK_FACTOR} while concatenating), above "
            f"max_memory_gib={config.max_memory_gib}. Do not load S0 whole: stream it with "
            "apt_ids.data.sampling.sample_per_file_streaming(chunk_source(config), "
            "'attack_category', frac, seed), or raise max_memory_gib deliberately."
        )
    stats = StreamStats()
    parts: list[pd.DataFrame] = []
    for _, chunk in iter_source_chunks(config, stats=stats):
        parts.append(chunk)
    schema = read_schema(config.raw_dir)
    names = [*schema.features, TIMESTAMP_COLUMN, ATTACK_TYPE_COLUMN, CATEGORY_COLUMN, LABEL_COLUMN]
    frame = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=names)
    del parts
    frame[SOURCE_FILE_COLUMN] = pd.Categorical.from_codes(
        np.repeat(np.arange(len(STEMS), dtype=np.int8), [stats.rows.get(s, 0) for s in STEMS]),
        categories=_STEM_INDEX,
    )
    return LoadedDataset(
        frame=frame,
        label_column=LABEL_COLUMN,
        category_column=CATEGORY_COLUMN,
        natural_positive_rate=float(frame[LABEL_COLUMN].mean()) if len(frame) else float("nan"),
        raw_label_column=ATTACK_TYPE_COLUMN,
        metadata_columns=(TIMESTAMP_COLUMN, SOURCE_FILE_COLUMN),
    )
