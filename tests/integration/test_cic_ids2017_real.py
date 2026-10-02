"""Structure-only checks of the real CIC-IDS2017 files. Asserts and prints no per-class counts."""

from __future__ import annotations

from pathlib import Path

import pytest

from apt_ids.data import cic_ids2017 as c
from apt_ids.util.config import DatasetConfig

RAW = Path(__file__).resolve().parents[2] / "data" / "raw" / "cic_ids2017"
# Data rows per file, as checked by docs/evidence/cic_ids2017_integrity.py (header lines excluded).
FILE_ROWS = {
    "Monday-WorkingHours.pcap_ISCX": 529_918,
    "Tuesday-WorkingHours.pcap_ISCX": 445_909,
    "Wednesday-workingHours.pcap_ISCX": 692_703,
    "Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX": 170_366,
    "Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX": 288_602,
    "Friday-WorkingHours-Morning.pcap_ISCX": 191_033,
    "Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX": 286_467,
    "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX": 225_745,
}
TOTAL_ROWS = 2_830_743
TABLE4_CLASSES = {
    "Benign", "DoS Hulk", "PortScan", "DDoS", "DoS GoldenEye", "FTP-Patator", "SSH-Patator",
    "DoS slowloris", "DoS Slowhttptest", "Bot", "Web Attack-Brute Force", "Web Attack-XSS",
    "Infiltration",
}  # fmt: skip


@pytest.mark.data
def test_real_structure() -> None:
    missing = [n for n in c.FILES if not (RAW / c.RAW_SUBDIR / n).is_file()]
    if missing:
        pytest.skip(f"CIC-IDS2017 files not present under {RAW}: {missing}")
    ds = c.load(DatasetConfig("cic_ids2017", RAW, None), seed=0)
    f = ds.frame
    assert len(f) == TOTAL_ROWS == sum(FILE_ROWS.values())
    assert f[c.SOURCE_FILE_COLUMN].astype(str).value_counts().to_dict() == FILE_ROWS
    assert list(f.columns[: c.N_FEATURES]) == list(
        c.read_header(RAW / c.RAW_SUBDIR / c.FILES[0]).names[:-1]
    )
    assert list(f.columns[c.N_FEATURES :]) == [
        c.ATTACK_TYPE_COLUMN, c.CATEGORY_COLUMN, c.LABEL_COLUMN, c.SOURCE_FILE_COLUMN,
    ]  # fmt: skip
    assert len(ds.feature_columns()) == c.N_FEATURES
    assert set(f[c.CATEGORY_COLUMN].astype(str)) <= set(c.CATEGORIES)
    assert (
        set(f[c.CATEGORY_COLUMN].astype(str)) - {"Heartbleed", "Web Attack-Sql Injection"}
        <= TABLE4_CLASSES
    )
    assert set(f[c.LABEL_COLUMN]) == {0, 1}
    assert 0.0 < ds.natural_positive_rate < 1.0
