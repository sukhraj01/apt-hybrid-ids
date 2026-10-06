"""One entry point that regenerates every M7a artefact from the committed logs (DEV-34).

``emit_all`` writes the tables (``results/tables``), the figures (``results/figures``) and the
curve sanity-gate CSVs (``results/analysis``). It reads ``results/logs`` and ``RESULTS.md`` only;
the tables step verifies provenance before it writes (``bench/tables.py``).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from apt_ids.bench.curves import compare_logs, summary_row
from apt_ids.bench.figures import build_figures, verify_sidecars
from apt_ids.bench.tables import DATASETS, write_csv, write_tables
from apt_ids.util.logging import get_logger

_log = get_logger(__name__)

GATE_FIELDS = (
    "dataset", "run_id", "source_run_id", "rule", "config_hash_equal", "n_compared", "n_nonzero",
    "max_abs_diff", "max_count_diff", "worst", "row_diff", "same_n_train", "same_n_test",
    "same_train_label_counts", "same_test_label_counts", "same_selected", "same_mi_ranking",
    "same_status", "verdict",
)  # fmt: skip
DETAIL_FIELDS = ("dataset", "run_id", "model", "name", "new", "old", "abs_diff")


def _platform(log: dict[str, Any]) -> str:
    return str(log["environment"].get("platform", ""))


def gate_rows(logs_dir: Path) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """The sanity gate of every curve log against its ``source_run_id`` log (DEV-34 item 8).

    Exact equality is required when both logs were made on Linux (ada); a log made on the Mac is
    compared under the cross-platform allowance. Returns (one row per curve log, the non-zero
    differences).
    """
    summary: list[dict[str, object]] = []
    detail: list[dict[str, object]] = []
    for dataset in DATASETS:
        for p in sorted(logs_dir.glob(f"curves_{dataset}_*.json")):
            new = json.loads(p.read_text("utf-8"))
            old_path = logs_dir / f"{new['source_run_id']}.json"
            old = json.loads(old_path.read_text("utf-8"))
            exact = _platform(new).startswith("Linux") and _platform(old).startswith("Linux")
            cmp = compare_logs(new, old, exact_required=exact)
            row = summary_row(dataset, cmp)
            row["rule"] = (
                f"{row['rule']} ({_platform(old).split('-')[0]} vs {_platform(new).split('-')[0]})"
            )
            summary.append(row)
            detail.extend(
                {"dataset": dataset, "run_id": cmp.run_id, "model": d.model, "name": d.name,
                 "new": d.new, "old": d.old, "abs_diff": d.abs_diff}
                for d in cmp.diffs
                if d.abs_diff != 0.0
            )  # fmt: skip
    return summary, detail


def emit_all(root: Path) -> list[str]:
    """Regenerate tables, figures and gate CSVs under ``root``; returns the verdicts of the gate."""
    logs, results_md = root / "results" / "logs", root / "RESULTS.md"
    tables = write_tables(logs, results_md, root / "results" / "tables")
    _log.info("wrote %d table files", len(tables))
    verdicts: list[str] = []
    if any(logs.glob("curves_*.json")):
        figs = build_figures(logs, results_md, root / "results" / "figures")
        _log.info("wrote %d figure files", len(figs))
        n = verify_sidecars(root / "results" / "figures", logs)
        _log.info("verified %d figure sidecars", n)
        summary, detail = gate_rows(logs)
        out = root / "results" / "analysis"
        out.mkdir(parents=True, exist_ok=True)
        write_csv(out / "m7a_curve_sanity_gate.csv", GATE_FIELDS, summary)
        write_csv(out / "m7a_curve_sanity_gate_nonzero.csv", DETAIL_FIELDS, detail)
        verdicts = [f"{r['dataset']} {r['run_id']}: {r['verdict']}" for r in summary]
    else:
        _log.warning("no curves_*.json logs: figures of class (b) and the gate are skipped")
    return verdicts
