"""CIC-IDS2017 loader: the eight ``MachineLearningCVE`` day files, 78 features + Label.

Schema, header handling, canonical class mapping and value rules: docs/DEVIATIONS.md DEV-21.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.api.types import union_categoricals

from apt_ids.data.contract import LoadedDataset, LoaderError
from apt_ids.util.config import DatasetConfig

RAW_SUBDIR = "MachineLearningCVE"
# The fixed chronological order of the concatenation (file names as distributed).
FILES: tuple[str, ...] = (
    "Monday-WorkingHours.pcap_ISCX.csv",
    "Tuesday-WorkingHours.pcap_ISCX.csv",
    "Wednesday-workingHours.pcap_ISCX.csv",
    "Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv",
    "Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv",
    "Friday-WorkingHours-Morning.pcap_ISCX.csv",
    "Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv",
    "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv",
)
N_FIELDS = 79
N_FEATURES = N_FIELDS - 1

LABEL_COLUMN = "label"
CATEGORY_COLUMN = "attack_category"
ATTACK_TYPE_COLUMN = "attack_type"
SOURCE_FILE_COLUMN = "source_file"
RAW_LABEL_NAME = "Label"  # the stripped name of the last header field

_U_REPLACEMENT = "�"
# Raw (whitespace-stripped) Label string -> canonical class name in the paper's Table 4 naming.
# The three web-attack labels carry U+FFFD between two ASCII spaces in this distribution
# ("Web Attack <U+FFFD> Brute Force"), the mangled en dash of the original files; Table 4 writes
# "Web Attack-Brute Force". Sql Injection and Heartbleed are absent from Table 4; their names
# follow the same pattern. Every mapping and its justification is listed in DEV-21.
LABEL_TO_CATEGORY: dict[str, str] = {
    "BENIGN": "Benign",
    "DoS Hulk": "DoS Hulk",
    "PortScan": "PortScan",
    "DDoS": "DDoS",
    "DoS GoldenEye": "DoS GoldenEye",
    "FTP-Patator": "FTP-Patator",
    "SSH-Patator": "SSH-Patator",
    "DoS slowloris": "DoS slowloris",
    "DoS Slowhttptest": "DoS Slowhttptest",
    "Bot": "Bot",
    f"Web Attack {_U_REPLACEMENT} Brute Force": "Web Attack-Brute Force",
    f"Web Attack {_U_REPLACEMENT} XSS": "Web Attack-XSS",
    f"Web Attack {_U_REPLACEMENT} Sql Injection": "Web Attack-Sql Injection",
    "Infiltration": "Infiltration",
    "Heartbleed": "Heartbleed",
}
CATEGORIES: tuple[str, ...] = tuple(dict.fromkeys(LABEL_TO_CATEGORY.values()))
BENIGN_CATEGORY = "Benign"
_BENIGN_RAW = "BENIGN"


@dataclass(frozen=True)
class HeaderInfo:
    """The stored header, its stripped form and what had to be disambiguated (DEV-21)."""

    original: tuple[str, ...]
    stripped: tuple[str, ...]
    names: tuple[str, ...]  # stripped and de-duplicated: the frame's column names

    @property
    def renamed(self) -> list[tuple[int, str, str]]:
        """(0-based position, stripped name, final name) of every de-duplicated name."""
        return [
            (i, s, n)
            for i, (s, n) in enumerate(zip(self.stripped, self.names, strict=True))
            if s != n
        ]


def mangle_duplicates(names: list[str]) -> list[str]:
    """Disambiguate repeated names with pandas' ``.1``, ``.2`` suffix rule (first occurrence kept).

    A suffixed name that already exists elsewhere in the list is skipped (as in pandas), so the
    result is always unique and deterministic.
    """
    seen: dict[str, int] = {}
    taken = set(names)
    out: list[str] = []
    used: set[str] = set()
    for name in names:
        if name not in used:
            used.add(name)
            seen.setdefault(name, 0)
            out.append(name)
            continue
        k = seen[name]
        while True:
            k += 1
            cand = f"{name}.{k}"
            if cand not in taken and cand not in used:
                break
        seen[name] = k
        used.add(cand)
        out.append(cand)
    return out


def read_header(path: Path) -> HeaderInfo:
    """Read the header record of one day file and build the frame's column names.

    Every name is stripped of leading and trailing whitespace and nothing else is changed. Repeated
    names (in the file, or created by stripping) get pandas' ``.1`` suffix; no column is dropped.
    Raises :class:`LoaderError` unless there are exactly :data:`N_FIELDS` fields and the last
    one is ``Label``.
    """
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            original = next(csv.reader(fh), None)
    except (OSError, UnicodeDecodeError) as exc:
        raise LoaderError(f"{path}: cannot read: {exc}") from exc
    if original is None:
        raise LoaderError(f"{path}: empty file")
    if len(original) != N_FIELDS:
        raise LoaderError(f"{path}: header has {len(original)} fields, expected {N_FIELDS}")
    stripped = [x.strip() for x in original]
    if stripped[-1] != RAW_LABEL_NAME:
        raise LoaderError(f"{path}: last header field is {stripped[-1]!r}, expected 'Label'")
    return HeaderInfo(tuple(original), tuple(stripped), tuple(mangle_duplicates(stripped)))


def _count_data_rows(path: Path) -> int:
    """Check every record has :data:`N_FIELDS` fields (raise naming the line); count data rows."""
    n = 0
    try:
        with open(path, "rb") as fh:
            for lineno, line in enumerate(fh, start=1):
                k = line.rstrip(b"\r\n").count(b",") + 1
                if k != N_FIELDS:
                    raise LoaderError(f"{path}: line {lineno}: expected {N_FIELDS} fields, got {k}")
                n += 1
    except OSError as exc:
        raise LoaderError(f"{path}: cannot read: {exc}") from exc
    return n - 1


def normalise_label(raw: str) -> str:
    """Map one raw ``Label`` value to its canonical class name; unknown values raise.

    The raw value is stripped of leading/trailing whitespace first (the mapping keys are the
    stripped strings); :data:`LABEL_TO_CATEGORY` lists every accepted spelling.
    """
    try:
        return LABEL_TO_CATEGORY[raw.strip()]
    except KeyError:
        raise LoaderError(
            f"unknown CIC-IDS2017 label: {raw!r} (code points {_codepoints(raw)})"
        ) from None


def _codepoints(text: str) -> list[str]:
    return [f"U+{ord(c):04X}" for c in text if ord(c) > 127 or c.isspace()]


def read_file(path: Path, header: HeaderInfo | None = None) -> pd.DataFrame:
    """Read one day file into the loaded schema (without ``source_file``).

    Columns: the 78 features as float64 under the stripped names (``NaN`` and +-``inf`` kept; the
    files' ``Infinity`` strings parse to ``inf``), ``attack_type`` (the stripped raw Label),
    ``attack_category`` (canonical name) and ``label`` (0 = BENIGN, 1 = anything else). No row is
    dropped or altered.
    """
    header = header or read_header(path)
    n_rows = _count_data_rows(path)
    feature_names = list(header.names[:N_FEATURES])
    dtypes: dict[str, type] = {c: np.float64 for c in feature_names}
    dtypes[header.names[-1]] = str
    try:
        raw = pd.read_csv(
            path,
            header=None,
            skiprows=1,
            names=list(header.names),
            dtype=dtypes,
            float_precision="round_trip",
            encoding="utf-8",
        )
    except (OSError, UnicodeDecodeError, ValueError, pd.errors.ParserError) as exc:
        raise LoaderError(f"{path}: cannot parse: {exc}") from exc
    if len(raw) != n_rows:
        raise LoaderError(f"{path}: parsed {len(raw)} rows but counted {n_rows} records")
    return _to_schema(raw, header)


def _to_schema(raw: pd.DataFrame, header: HeaderInfo) -> pd.DataFrame:
    label_raw = raw[header.names[-1]]
    if label_raw.isna().any():
        raise LoaderError("missing Label value")
    attack_type = label_raw.str.strip().astype("category")
    cats = [str(c) for c in attack_type.cat.categories]
    mapped = np.array([normalise_label(c) for c in cats], dtype=object)
    benign = np.array([c == _BENIGN_RAW for c in cats])
    codes = attack_type.cat.codes.to_numpy()
    frame = raw.iloc[:, :N_FEATURES].copy()
    frame[ATTACK_TYPE_COLUMN] = attack_type
    frame[CATEGORY_COLUMN] = pd.Categorical(mapped[codes] if cats else np.array([], dtype=object))
    frame[LABEL_COLUMN] = (~benign[codes]).astype("int64") if cats else np.array([], dtype="int64")
    return frame


def load(config: DatasetConfig, seed: int) -> LoadedDataset:
    """Load the eight day files (``config.raw_dir / "MachineLearningCVE"``): stage S0.

    Plain concatenation in the fixed chronological order of :data:`FILES`; no row is filtered and
    no value is cleaned (``NaN`` and +-``inf`` stay; the 78 features are all float64, which holds
    every integer in the files exactly). Header names are stripped of surrounding whitespace only;
    repeated names get a ``.1`` suffix (DEV-21). ``attack_type`` is the stripped raw Label,
    ``attack_category`` the canonical class (:data:`LABEL_TO_CATEGORY`, unknown labels raise),
    ``label`` is 0 for BENIGN and 1 otherwise. ``source_file`` (category dtype, the file stems) is
    listed in ``metadata_columns``.

    Sampling (S1) is never done here: ``config.sample_frac`` is deliberately ignored (DEV-18
    Amendment 2); ``seed`` is accepted for the shared loader signature and unused.
    """
    base = config.raw_dir / RAW_SUBDIR
    paths = [base / name for name in FILES]
    for p in paths:
        if not p.is_file():
            raise LoaderError(f"missing CIC-IDS2017 file: {p}")
    header = read_header(paths[0])
    for p in paths[1:]:
        if read_header(p).stripped != header.stripped:
            raise LoaderError(f"{p}: header differs from {paths[0].name}")
    counts = [_count_data_rows(p) for p in paths]
    feature_names = list(header.names[:N_FEATURES])
    values = np.empty((sum(counts), N_FEATURES), dtype=np.float64)
    types: list[pd.Categorical] = []
    cats: list[pd.Categorical] = []
    labels: list[np.ndarray] = []
    start = 0
    for p, n in zip(paths, counts, strict=True):
        part = read_file(p, header)
        values[start : start + n] = part[feature_names].to_numpy(dtype=np.float64)
        types.append(pd.Categorical(part[ATTACK_TYPE_COLUMN]))
        cats.append(pd.Categorical(part[CATEGORY_COLUMN]))
        labels.append(part[LABEL_COLUMN].to_numpy())
        start += n
        del part
    frame = pd.DataFrame(values, columns=feature_names, copy=False)
    frame[ATTACK_TYPE_COLUMN] = union_categoricals(types)
    frame[CATEGORY_COLUMN] = union_categoricals(cats)
    frame[LABEL_COLUMN] = np.concatenate(labels)
    frame[SOURCE_FILE_COLUMN] = pd.Categorical.from_codes(
        np.repeat(np.arange(len(paths), dtype=np.int8), counts),
        pd.Index([Path(n).stem for n in FILES]),
    )
    return LoadedDataset(
        frame=frame,
        label_column=LABEL_COLUMN,
        category_column=CATEGORY_COLUMN,
        natural_positive_rate=float(frame[LABEL_COLUMN].mean()),
        raw_label_column=ATTACK_TYPE_COLUMN,
        metadata_columns=(SOURCE_FILE_COLUMN,),
    )
