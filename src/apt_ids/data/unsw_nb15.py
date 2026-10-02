"""UNSW-NB15 loader: the official partition (training then testing set) or the four raw CSVs.

Schema, encodings, boundary rule and category normalisation: docs/DEVIATIONS.md DEV-19.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.api.types import union_categoricals

from apt_ids.data.contract import LoadedDataset, LoaderError
from apt_ids.util.config import DatasetConfig
from apt_ids.util.logging import get_logger

_log = get_logger(__name__)

PARTITION_FILES = ("UNSW_NB15_training-set.csv", "UNSW_NB15_testing-set.csv")
RAW_FILES = tuple(f"UNSW-NB15_{k}.csv" for k in (1, 2, 3, 4))
FEATURES_FILE = "NUSW-NB15_features.csv"
SOURCES = ("partition", "raw")

LABEL_COLUMN = "label"
CATEGORY_COLUMN = "attack_category"
ATTACK_TYPE_COLUMN = "attack_type"
SOURCE_FILE_COLUMN = "source_file"
ID_COLUMN = "id"

# The ten normalised categories (nine attack families + Normal): DEV-19.
CATEGORIES: tuple[str, ...] = (
    "Normal",
    "Generic",
    "Exploits",
    "Fuzzers",
    "DoS",
    "Reconnaissance",
    "Analysis",
    "Backdoor",
    "Shellcode",
    "Worms",
)
# Spelling variants seen in the files / documents, after whitespace stripping. "Backdoors":
# raw CSV 1 (data) and the description PDF / features file text; the partition files write
# "Backdoor". Every mapping and its source is listed in DEV-19.
CATEGORY_VARIANTS: dict[str, str] = {"Backdoors": "Backdoor"}

# Canonical lower_snake names. The partition header is the canonical spelling; the raw files'
# names (NUSW-NB15_features.csv) are lower-cased, whitespace-stripped, then aliased to it.
PARTITION_COLUMNS: tuple[str, ...] = tuple(
    "id dur proto service state spkts dpkts sbytes dbytes rate sttl dttl sload dload sloss dloss "
    "sinpkt dinpkt sjit djit swin stcpb dtcpb dwin tcprtt synack ackdat smean dmean trans_depth "
    "response_body_len ct_srv_src ct_state_ttl ct_dst_ltm ct_src_dport_ltm ct_dst_sport_ltm "
    "ct_dst_src_ltm is_ftp_login ct_ftp_cmd ct_flw_http_mthd ct_src_ltm ct_srv_dst "
    "is_sm_ips_ports attack_cat label".split()
)
RAW_COLUMNS: tuple[str, ...] = tuple(
    "srcip sport dstip dsport proto state dur sbytes dbytes sttl dttl sloss dloss service sload "
    "dload spkts dpkts swin dwin stcpb dtcpb smean dmean trans_depth response_body_len sjit djit "
    "stime ltime sinpkt dinpkt tcprtt synack ackdat is_sm_ips_ports ct_state_ttl ct_flw_http_mthd "
    "is_ftp_login ct_ftp_cmd ct_srv_src ct_srv_dst ct_dst_ltm ct_src_ltm ct_src_dport_ltm "
    "ct_dst_sport_ltm ct_dst_src_ltm attack_cat label".split()
)
# Features-file name (lower-cased, whitespace removed) -> canonical name. Where the two sources
# differ the partition's spelling wins (DEV-19).
RAW_NAME_ALIASES: dict[str, str] = {
    "smeansz": "smean",
    "dmeansz": "dmean",
    "res_bdy_len": "response_body_len",
    "sintpkt": "sinpkt",
    "dintpkt": "dinpkt",
}
IDENTIFIER_COLUMNS: tuple[str, ...] = ("srcip", "sport", "dstip", "dsport", "stime", "ltime")

_STR_COLUMNS = frozenset({"srcip", "sport", "dstip", "dsport", "proto", "state", "service"})
_FLOAT_COLUMNS = frozenset(
    "dur rate sload dload sinpkt dinpkt sjit djit tcprtt synack ackdat".split()
)
# Numeric columns that the data may leave blank are kept float64 (NaN); all others declared
# integer are cast to int64 when no value is missing.
_INT_COLUMNS = (set(PARTITION_COLUMNS) | set(RAW_COLUMNS)) - (
    _STR_COLUMNS | _FLOAT_COLUMNS | {"attack_cat", "label"}
)
_CHUNK_ROWS = 250_000


@dataclass(frozen=True)
class RawRead:
    """The raw-source frame plus how many boundary repeats were dropped (DEV-19)."""

    frame: pd.DataFrame
    boundary_dropped: int


def canonical_raw_name(name: str) -> str:
    """Map one ``NUSW-NB15_features.csv`` ``Name`` value to its canonical lower_snake name."""
    squeezed = re.sub(r"\s+", "", name).lower()
    return RAW_NAME_ALIASES.get(squeezed, squeezed)


def read_features_names(path: Path) -> tuple[str, ...]:
    """Read the 49 raw column names from the features file (cp1252) and canonicalise them.

    Raises :class:`LoaderError` when the file cannot be read or decoded, has no ``Name`` column,
    or the canonical names are not exactly :data:`RAW_COLUMNS` in order.
    """
    try:
        with open(path, encoding="cp1252", newline="") as fh:
            rows = list(csv.reader(fh))
    except (OSError, UnicodeDecodeError) as exc:
        raise LoaderError(f"{path}: cannot read as cp1252: {exc}") from exc
    if not rows or "Name" not in rows[0]:
        raise LoaderError(f"{path}: no 'Name' column in the header")
    idx = rows[0].index("Name")
    names = tuple(canonical_raw_name(r[idx]) for r in rows[1:] if len(r) > idx and r[idx].strip())
    if names != RAW_COLUMNS:
        diff = sorted(set(names) ^ set(RAW_COLUMNS))
        raise LoaderError(f"{path}: canonical column names differ from the expected 49: {diff}")
    return names


def normalise_category(raw: str, label: int) -> str:
    """Normalise one raw ``attack_cat`` value to a member of :data:`CATEGORIES`.

    Whitespace is stripped; a blank value is ``"Normal"`` only when ``label == 0``;
    :data:`CATEGORY_VARIANTS` are mapped; anything else raises :class:`LoaderError`.
    """
    value = raw.strip()
    if value == "":
        if label != 0:
            raise LoaderError("blank attack_cat on a row whose label is not 0")
        return "Normal"
    value = CATEGORY_VARIANTS.get(value, value)
    if value not in CATEGORIES:
        raise LoaderError(f"unknown UNSW-NB15 attack category: {raw!r}")
    return value


def _check_field_counts(path: Path, n_fields: int) -> None:
    """Raise :class:`LoaderError` naming the 1-based line of the first wrong field count."""
    try:
        with open(path, "rb") as fh:
            for lineno, line in enumerate(fh, start=1):
                n = line.rstrip(b"\r\n").count(b",") + 1
                if n != n_fields:
                    raise LoaderError(f"{path}: line {lineno}: expected {n_fields} fields, got {n}")
    except OSError as exc:
        raise LoaderError(f"{path}: cannot read: {exc}") from exc


def _first_line(path: Path) -> bytes:
    with open(path, "rb") as fh:
        line = fh.readline()
    if line.startswith(b"\xef\xbb\xbf"):
        line = line[3:]
    return line.rstrip(b"\r\n")


def _last_line(path: Path) -> bytes:
    """The last non-empty line of ``path`` without its terminator (reads the file's tail only)."""
    with open(path, "rb") as fh:
        fh.seek(0, 2)
        size = fh.tell()
        fh.seek(max(0, size - 65_536))
        tail = fh.read()
    if size <= 65_536 and tail.startswith(b"\xef\xbb\xbf"):
        tail = tail[3:]
    lines = [x for x in tail.split(b"\n") if x.strip(b"\r")]
    if not lines:
        raise LoaderError(f"{path}: empty file")
    return lines[-1].rstrip(b"\r")


def _numeric(values: pd.Series, name: str, source: Path) -> np.ndarray:
    """Parse one string column as float64; blank/whitespace-only cells become NaN."""
    stripped = values.str.strip()
    try:
        out = pd.to_numeric(stripped.where(stripped != ""), errors="raise")
    except (ValueError, TypeError) as exc:
        raise LoaderError(f"{source}: column {name!r} has a non-numeric value: {exc}") from exc
    return out.to_numpy(dtype="float64")


def _read_files(
    paths: list[Path],
    names: tuple[str, ...],
    header: bool,
    skip_first_row: list[bool],
) -> pd.DataFrame:
    """Read ``paths`` in order into one typed frame (column names ``names``), chunk by chunk.

    Numeric columns are parsed from text to float64 chunk-wise (no 2.5M x 49 object frame is
    ever built), string columns become ``category``. ``skip_first_row[k]`` drops the first data
    row of file ``k`` (the boundary rule). ``source_file`` is added with the file stems.
    """
    num_parts: dict[str, list[np.ndarray]] = {
        c: [] for c in names if c not in _STR_COLUMNS and c != "attack_cat"
    }
    cat_parts: dict[str, list[pd.Categorical]] = {
        c: [] for c in names if c in _STR_COLUMNS or c == "attack_cat"
    }
    stems: list[str] = []
    file_codes: list[np.ndarray] = []
    for k, path in enumerate(paths):
        stems.append(path.stem)
        skip = ([0] if header else []) + ([1 if header else 0] if skip_first_row[k] else [])
        try:
            reader = pd.read_csv(
                path,
                header=None,
                names=list(names),
                skiprows=skip,
                dtype="str",
                keep_default_na=False,
                encoding="utf-8-sig",
                chunksize=_CHUNK_ROWS,
            )
            for chunk in reader:
                for col in num_parts:
                    num_parts[col].append(_numeric(chunk[col], col, path))
                for col in cat_parts:
                    cat_parts[col].append(pd.Categorical(chunk[col]))
                file_codes.append(np.full(len(chunk), k, dtype=np.int8))
        except (OSError, UnicodeDecodeError, pd.errors.ParserError) as exc:
            raise LoaderError(f"{path}: cannot parse: {exc}") from exc
    data: dict[str, object] = {}
    for col in names:
        if col in cat_parts:
            data[col] = union_categoricals(cat_parts[col])
            cat_parts[col] = []
        else:
            arr = np.concatenate(num_parts[col])
            num_parts[col] = []
            if col in _INT_COLUMNS and not np.isnan(arr).any():
                data[col] = arr.astype("int64")
            else:
                data[col] = arr
    data[SOURCE_FILE_COLUMN] = pd.Categorical.from_codes(
        np.concatenate(file_codes), pd.Index(stems)
    )
    return pd.DataFrame(data)


def _finish(frame: pd.DataFrame, metadata: tuple[str, ...], id_first: bool) -> LoadedDataset:
    """Add ``attack_type`` / ``attack_category``, validate ``label``, order the columns."""
    label = frame["label"]
    if not label.isin([0, 1]).all():
        bad = sorted(label[~label.isin([0, 1])].unique().tolist())
        raise LoaderError(f"label values outside {{0, 1}}: {bad}")
    frame["label"] = label.astype("int64")
    attack_type = frame.pop("attack_cat").astype("category")
    frame[ATTACK_TYPE_COLUMN] = attack_type
    cats = list(attack_type.cat.categories)
    mapped = np.array([normalise_category(c, 0) for c in cats], dtype=object)
    codes = attack_type.cat.codes.to_numpy()
    blank_codes = [i for i, c in enumerate(cats) if c.strip() == ""]
    if blank_codes and bool((np.isin(codes, blank_codes) & (frame["label"].to_numpy() != 0)).any()):
        raise LoaderError("blank attack_cat on a row whose label is not 0")
    frame[CATEGORY_COLUMN] = mapped[codes] if len(cats) else np.array([], dtype=object)
    features = [
        c
        for c in frame.columns
        if c not in (ATTACK_TYPE_COLUMN, CATEGORY_COLUMN, "label", SOURCE_FILE_COLUMN, ID_COLUMN)
    ]
    head = [ID_COLUMN] if id_first else []
    frame = frame[
        [*head, *features, ATTACK_TYPE_COLUMN, CATEGORY_COLUMN, "label", SOURCE_FILE_COLUMN]
    ]
    return LoadedDataset(
        frame=frame,
        label_column=LABEL_COLUMN,
        category_column=CATEGORY_COLUMN,
        natural_positive_rate=float(frame["label"].mean()),
        raw_label_column=ATTACK_TYPE_COLUMN,
        metadata_columns=metadata,
    )


def _require_files(raw_dir: Path, names: tuple[str, ...]) -> list[Path]:
    paths = [raw_dir / n for n in names]
    for p in paths:
        if not p.is_file():
            raise LoaderError(f"missing UNSW-NB15 file: {p}")
    return paths


def _check_partition_header(path: Path) -> None:
    try:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            header = fh.readline().rstrip("\r\n").split(",")
    except (OSError, UnicodeDecodeError) as exc:
        raise LoaderError(f"{path}: cannot read: {exc}") from exc
    if tuple(header) != PARTITION_COLUMNS:
        raise LoaderError(f"{path}: header is not the expected 45 partition columns: {header}")


def read_partition(raw_dir: Path) -> pd.DataFrame:
    """Read the training then the testing partition file (header, 45 fields, BOM, CRLF)."""
    paths = _require_files(raw_dir, PARTITION_FILES)
    for p in paths:
        _check_partition_header(p)
        _check_field_counts(p, len(PARTITION_COLUMNS))
    return _read_files(paths, PARTITION_COLUMNS, True, [False, False])


def read_raw(raw_dir: Path) -> RawRead:
    """Read the four raw CSVs (no header, 49 fields) with the boundary-repeat rule applied.

    The first data line of file k+1 is dropped when it is byte-identical (ignoring the line
    terminator and, for file 1, the BOM) to the last data line of file k. The number dropped is
    returned in :attr:`RawRead.boundary_dropped` and logged.
    """
    paths = _require_files(raw_dir, RAW_FILES)
    names = read_features_names(raw_dir / FEATURES_FILE)
    for p in paths:
        _check_field_counts(p, len(RAW_COLUMNS))
    skip = [False] + [
        _first_line(b) == _last_line(a) for a, b in zip(paths, paths[1:], strict=False)
    ]
    frame = _read_files(paths, names, False, skip)
    dropped = sum(skip)
    _log.info("UNSW-NB15 raw: dropped %d boundary repeat row(s)", dropped)
    return RawRead(frame, dropped)


def load_raw(raw_dir: Path) -> tuple[LoadedDataset, int]:
    """The raw source as a :class:`LoadedDataset` plus the number of boundary repeats dropped.

    ``source_file`` and the six identifier columns (``IDENTIFIER_COLUMNS``) are ``metadata_columns``
    (Q7, DEV-19 Amendment 2): they stay in ``frame`` but never reach ``feature_columns()``.
    """
    rr = read_raw(raw_dir)
    return _finish(rr.frame, (SOURCE_FILE_COLUMN, *IDENTIFIER_COLUMNS), False), rr.boundary_dropped


def load(config: DatasetConfig, seed: int) -> LoadedDataset:
    """Load UNSW-NB15 from ``config.source`` (``"partition"`` or ``"raw"``): stage S0.

    ``config.source`` is required: ``None`` or any other value raises :class:`LoaderError`.

    * ``"partition"``: ``UNSW_NB15_training-set.csv`` then ``UNSW_NB15_testing-set.csv``
      (``source_file`` = the file stems); ``id`` is kept and listed in ``metadata_columns``.
    * ``"raw"``: ``UNSW-NB15_1..4.csv`` in order with boundary repeats dropped
      (:func:`read_raw`); column names come from ``NUSW-NB15_features.csv``. The identifier
      columns (srcip, sport, dstip, dsport, stime, ltime) are ``metadata_columns`` together with
      ``source_file`` (Q7 decided, DEV-19 Amendment 2); they stay in ``frame`` as strings /
      numbers (``sport``/``dsport`` stay strings: the files hold hex and ``-`` values).

    ``attack_type`` is the file's own ``attack_cat`` string, untouched; ``attack_category`` is
    its normalisation (:func:`normalise_category`, DEV-19); ``label`` is the file's own binary
    label. Sampling is never done here: ``config.sample_frac`` is deliberately ignored (DEV-18
    Amendment 2); ``seed`` is accepted for the shared loader signature and unused.
    """
    if config.source not in SOURCES:
        raise LoaderError(f"config.source must be one of {list(SOURCES)}, got {config.source!r}")
    if config.source == "partition":
        return _finish(read_partition(config.raw_dir), (SOURCE_FILE_COLUMN, ID_COLUMN), True)
    return load_raw(config.raw_dir)[0]
