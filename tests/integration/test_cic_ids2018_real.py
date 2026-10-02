"""Structure-only checks of the real CSE-CIC-IDS2018 files. Asserts and prints no per-class counts.

Reads headers, the first 1,000 data lines of every file (copied into a temporary directory) and, for
the three small files that hold repeated header lines, their label column; row and artifact counts
come from the acquisition's integrity sidecar.
"""

from __future__ import annotations

import itertools
import json
from pathlib import Path

import pytest

from apt_ids.data import cic_ids2018 as m
from apt_ids.data.contract import LoaderError
from apt_ids.util.config import DatasetConfig

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "cse_cic_ids2018"
SIDECARS = sorted((ROOT / "results" / "logs").glob("cse_cic_ids2018_integrity_mac_*.json"))
# Repeated header lines inside the data, from the acquisition (session 16, integrity sidecar).
ARTIFACT_FILES = {
    "Friday-16-02-2018_TrafficForML_CICFlowMeter": 1,
    "Wednesday-28-02-2018_TrafficForML_CICFlowMeter": 33,
    "Thursday-01-03-2018_TrafficForML_CICFlowMeter": 25,
}


def _require_data() -> None:
    missing = [n for n in m.FILES if not (RAW / n).is_file()]
    if missing:
        pytest.skip(f"CSE-CIC-IDS2018 files not present under {RAW}: {missing}")


def _recorded() -> dict[str, dict[str, int]]:
    if not SIDECARS:
        pytest.skip("no CSE-CIC-IDS2018 integrity sidecar under results/logs/")
    files = json.loads(SIDECARS[-1].read_text())["files"]
    return {
        Path(name).stem: {
            "rows": info["structure"]["data_rows_excl_header_and_repeated_headers"],
            "artifacts": info["structure"]["repeated_header_lines"],
        }
        for name, info in files.items()
    }


def _mini(tmp_path: Path, whole: set[str], data_lines: int = 1000) -> DatasetConfig:
    """A directory with every file name: symlinks for ``whole`` stems, else the first lines only."""
    for name in m.FILES:
        if Path(name).stem in whole:
            (tmp_path / name).symlink_to(RAW / name)
        else:
            with open(RAW / name, "rb") as fh:
                (tmp_path / name).write_bytes(b"".join(itertools.islice(fh, data_lines + 1)))
    return DatasetConfig("cse_cic_ids2018", tmp_path, None)


@pytest.mark.data
def test_real_headers_and_first_thousand_rows_of_every_file(tmp_path: Path) -> None:
    _require_data()
    schema = m.read_schema(RAW)
    assert len(schema.columns) == m.N_COMMON and len(schema.features) == m.N_FEATURES
    assert {s: h.dropped for s, h in schema.headers.items() if h.dropped} == {
        m.STEMS[3]: m.EXTRA_COLUMNS
    }
    assert not any(h.reordered for h in schema.headers.values())
    ds = m.load(_mini(tmp_path, set()), seed=0)
    f = ds.frame
    expected_rows = {}  # prefix lines that are not a copy of the header line (one file has one)
    for name in m.FILES:
        lines = (tmp_path / name).read_bytes().splitlines()
        expected_rows[Path(name).stem] = sum(1 for x in lines[1:] if x != lines[0])
    assert sum(expected_rows.values()) >= 10 * 1000 - 3
    assert len(f) == sum(expected_rows.values())
    assert list(f.columns) == [
        *schema.features, "Timestamp", "attack_type", "attack_category", "label", "source_file",
    ]  # fmt: skip
    assert list(f["source_file"].cat.categories) == list(m.STEMS)
    assert f["source_file"].astype(str).tolist() == [
        s for s in m.STEMS for _ in range(expected_rows[s])
    ]
    assert len(ds.feature_columns()) == 78 and ds.metadata_columns == ("Timestamp", "source_file")
    assert all(f[c].dtype == "float64" for c in ds.feature_columns())
    assert f["Timestamp"].str.fullmatch(r"\d\d/\d\d/\d{4} \d\d:\d\d:\d\d").all()
    assert set(f["label"]) <= {0, 1} and set(f["attack_category"].astype(str)) <= set(m.CATEGORIES)


@pytest.mark.data
def test_repeated_header_lines_of_the_three_small_files_match_the_acquisition(
    tmp_path: Path,
) -> None:
    _require_data()
    rec = _recorded()
    assert {s: r["artifacts"] for s, r in rec.items() if r["artifacts"]} == ARTIFACT_FILES
    cfg = _mini(tmp_path, set(ARTIFACT_FILES))
    stats = m.StreamStats()
    for _ in m.iter_source_chunks(cfg, 250_000, columns=["label"], stats=stats):
        pass
    for stem, n_artifacts in ARTIFACT_FILES.items():
        assert stats.header_artifacts[stem] == n_artifacts
        assert stats.rows[stem] == rec[stem]["rows"]


@pytest.mark.data
def test_the_default_memory_guard_refuses_the_whole_dataset() -> None:
    _require_data()
    cfg = DatasetConfig("cse_cic_ids2018", RAW, None)
    rows, peak = m.estimate_load_bytes(cfg)
    assert peak > cfg.max_memory_gib * 2**30
    assert abs(rows - sum(r["rows"] for r in _recorded().values())) < 0.1 * rows
    with pytest.raises(LoaderError, match="sample_per_file_streaming"):
        m.load(cfg, seed=0)
