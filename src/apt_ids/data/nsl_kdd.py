"""NSL-KDD loader: ``KDDTrain+`` then ``KDDTest+``, 41 features + label + difficulty.

Schema, category mapping and rounding rule: docs/DEVIATIONS.md DEV-18.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from apt_ids.data.contract import LoadedDataset, LoaderError
from apt_ids.util.config import DatasetConfig

TRAIN_FILE = "KDDTrain+.txt"
TEST_FILE = "KDDTest+.txt"

_INT_FEATURES = (
    "duration src_bytes dst_bytes land wrong_fragment urgent hot num_failed_logins logged_in "
    "num_compromised root_shell su_attempted num_root num_file_creations num_shells "
    "num_access_files num_outbound_cmds is_host_login is_guest_login count srv_count "
    "dst_host_count dst_host_srv_count"
).split()
_STR_FEATURES = ["protocol_type", "service", "flag"]
_FLOAT_FEATURES = (
    "serror_rate srv_serror_rate rerror_rate srv_rerror_rate same_srv_rate diff_srv_rate "
    "srv_diff_host_rate dst_host_same_srv_rate dst_host_diff_srv_rate "
    "dst_host_same_src_port_rate dst_host_srv_diff_host_rate dst_host_serror_rate "
    "dst_host_srv_serror_rate dst_host_rerror_rate dst_host_srv_rerror_rate"
).split()

# The standard KDD Cup 99 feature order.
_FEATURE_STR = (
    "duration protocol_type service flag src_bytes dst_bytes land wrong_fragment urgent hot "
    "num_failed_logins logged_in num_compromised root_shell su_attempted num_root "
    "num_file_creations num_shells num_access_files num_outbound_cmds is_host_login "
    "is_guest_login count srv_count serror_rate srv_serror_rate rerror_rate srv_rerror_rate "
    "same_srv_rate diff_srv_rate srv_diff_host_rate dst_host_count dst_host_srv_count "
    "dst_host_same_srv_rate dst_host_diff_srv_rate dst_host_same_src_port_rate "
    "dst_host_srv_diff_host_rate dst_host_serror_rate dst_host_srv_serror_rate "
    "dst_host_rerror_rate dst_host_srv_rerror_rate"
)
FEATURE_NAMES: tuple[str, ...] = tuple(_FEATURE_STR.split())
RAW_COLUMNS: tuple[str, ...] = (*FEATURE_NAMES, "label", "difficulty")
N_FIELDS = len(RAW_COLUMNS)

_DTYPES: dict[str, str] = {
    **dict.fromkeys(_INT_FEATURES, "int64"),
    **dict.fromkeys(_FLOAT_FEATURES, "float64"),
    **dict.fromkeys(_STR_FEATURES, "object"),
    "label": "object",
    "difficulty": "int64",
}

CATEGORIES: tuple[str, ...] = ("normal", "DoS", "Probe", "R2L", "U2R")

# [RECALLED] from public documentation; per-label sources and the one disputed pair are in
# DEV-18. Category is used for stratification/reporting only, never for the paper's binary label.
_DOS = "back land neptune pod smurf teardrop apache2 mailbomb processtable udpstorm".split()
_PROBE = "ipsweep nmap portsweep satan mscan saint".split()
_R2L = (
    "ftp_write guess_passwd imap multihop phf spy warezclient warezmaster named sendmail "
    "snmpgetattack snmpguess worm xlock xsnoop"
).split()
_U2R = "buffer_overflow loadmodule perl rootkit httptunnel ps sqlattack xterm".split()
ATTACK_CATEGORY: dict[str, str] = {
    "normal": "normal",
    **dict.fromkeys(_DOS, "DoS"),
    **dict.fromkeys(_PROBE, "Probe"),
    **dict.fromkeys(_R2L, "R2L"),
    **dict.fromkeys(_U2R, "U2R"),
}

LABEL_COLUMN = "label"
CATEGORY_COLUMN = "attack_category"
ATTACK_TYPE_COLUMN = "attack_type"
SOURCE_FILE_COLUMN = "source_file"


def read_nsl_kdd_file(path: Path) -> pd.DataFrame:
    """Read one headerless NSL-KDD file into :data:`RAW_COLUMNS` with the documented dtypes.

    Raises :class:`LoaderError` naming the 1-based line number for a wrong field count, and for
    a value that does not parse as its column's dtype (which is also how a header is caught).
    """
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            for lineno, line in enumerate(fh, start=1):
                n = line.rstrip("\r\n").count(",") + 1
                if n != N_FIELDS:
                    raise LoaderError(f"{path}: line {lineno}: expected {N_FIELDS} fields, got {n}")
    except OSError as exc:
        raise LoaderError(f"{path}: cannot read: {exc}") from exc
    try:
        return pd.read_csv(
            path, header=None, names=list(RAW_COLUMNS), dtype=_DTYPES, keep_default_na=False
        )
    except (ValueError, TypeError) as exc:
        raise LoaderError(f"{path}: value does not match the NSL-KDD schema: {exc}") from exc


def load(config: DatasetConfig, seed: int) -> LoadedDataset:
    """Load ``KDDTrain+`` then ``KDDTest+`` as one frame: stage S0, never sampled.

    Plain concatenation in that order: no set-union (DEV-18). ``difficulty`` is dropped; the raw
    string label becomes ``attack_type``, ``attack_category`` is added, and ``label`` is the
    paper's binary label (0 = normal, 1 = any attack). ``source_file`` (category dtype, values
    ``"KDDTrain+"`` / ``"KDDTest+"``) records each row's file and is listed in
    ``metadata_columns``: it is never a feature (DEV-18 Amendment, decisions 1-2).

    Sampling (S1) is never done here (decision 4): ``config.sample_frac`` is deliberately
    ignored; the caller applies ``stratified_sample(..., within="source_file")``. ``seed`` is
    accepted for the shared loader signature and unused.
    """
    parts = []
    stems = []
    for name in (TRAIN_FILE, TEST_FILE):
        path = config.raw_dir / name
        if not path.is_file():
            raise LoaderError(f"missing NSL-KDD file: {path}")
        part = read_nsl_kdd_file(path)
        part[SOURCE_FILE_COLUMN] = Path(name).stem
        stems.append(Path(name).stem)
        parts.append(part)
    raw = pd.concat(parts, ignore_index=True).drop(columns="difficulty")
    raw[SOURCE_FILE_COLUMN] = pd.Categorical(raw[SOURCE_FILE_COLUMN], categories=stems)

    frame = raw.rename(columns={"label": ATTACK_TYPE_COLUMN})
    unknown = sorted(set(frame[ATTACK_TYPE_COLUMN]) - set(ATTACK_CATEGORY))
    if unknown:
        raise LoaderError(f"unknown NSL-KDD attack label(s): {unknown}")
    frame[CATEGORY_COLUMN] = frame[ATTACK_TYPE_COLUMN].map(ATTACK_CATEGORY)
    frame[LABEL_COLUMN] = (frame[CATEGORY_COLUMN] != "normal").astype("int64")
    frame = frame[
        [*FEATURE_NAMES, ATTACK_TYPE_COLUMN, CATEGORY_COLUMN, LABEL_COLUMN, SOURCE_FILE_COLUMN]
    ]
    return LoadedDataset(
        frame=frame,
        label_column=LABEL_COLUMN,
        category_column=CATEGORY_COLUMN,
        natural_positive_rate=float(frame[LABEL_COLUMN].mean()),
        raw_label_column=ATTACK_TYPE_COLUMN,
        metadata_columns=(SOURCE_FILE_COLUMN,),
    )
