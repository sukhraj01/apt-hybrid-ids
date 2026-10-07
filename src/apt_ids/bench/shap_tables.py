"""SHAP tables from the committed ``shap_*`` logs, with per-number provenance (DEV-36).

Every row is computed from the unit logs only (``results/logs/shap_*.json``); nothing is recomputed
from data. Numbers are printed from the logged floats with fixed formats, so a row is a function of
the log bytes. ``shap_provenance.csv`` lists every printed value with the log id and SHA-256 it
comes from; ``verify_shap_provenance`` re-reads the logs, re-derives every row and refuses on any
difference. Descriptive only: no table claims a cause.
"""

from __future__ import annotations

import csv
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from apt_ids.bench.tables import DATASETS, LoadedLog, TraceabilityError, sha256_bytes, write_csv
from apt_ids.features.ranking import compare_rankings, top_overlap

MODE_KEYS = ("paper_mode", "honest_U")
MODE_NAMES = {"paper_mode": "paper_mode seed 0", "honest_U": "honest_mode arm U fold 0"}
MODELS = ("random_forest", "xgboost")
SPACE_SHORT = {"probability": "probability", "log_odds": "log-odds"}
NO_PORT = "no port-number column in the model matrix"
VALUE_FMT = "{:.6f}"

SUMMARY_FIELDS = (
    "dataset", "mode", "model", "output_space", "n_explained", "n_features", "top5",
    "port_column", "port_rank", "port_mean_abs_shap", "port_mi_rank", "port_note",
    "spearman_shap_vs_mi", "spearman_n", "additivity_max_abs_error", "additivity_ok",
    "gate", "log",
)  # fmt: skip
TOP10_FIELDS = (
    "dataset",
    "mode",
    "model",
    "output_space",
    "rank",
    "feature",
    "mean_abs_shap",
    "log",
)
ALL_FIELDS = TOP10_FIELDS
AGREEMENT_FIELDS = (
    "dataset", "model", "output_space", "top5_overlap", "top10_overlap",
    "spearman_paper_vs_honest", "spearman_n", "port_rank_paper_mode", "port_rank_honest_U", "logs",
)  # fmt: skip


def load_shap_logs(logs_dir: Path) -> list[LoadedLog]:
    """Every ``shap_*.json`` in ``logs_dir`` with its file SHA-256, sorted by name."""
    out = []
    for p in sorted(logs_dir.glob("shap_*.json")):
        raw = p.read_bytes()
        out.append(LoadedLog(json.loads(raw), sha256_bytes(raw)))
    return out


def mode_key(log: Mapping[str, Any]) -> str:
    return "paper_mode" if log["mode"] == "paper" else f"honest_{log['arm']}"


def index_logs(logs: Sequence[LoadedLog]) -> dict[tuple[str, str], LoadedLog]:
    """(dataset, mode key) -> log; two logs for one key are an error."""
    out: dict[tuple[str, str], LoadedLog] = {}
    for lg in logs:
        key = (str(lg.data["dataset"]), mode_key(lg.data))
        if key in out:
            raise TraceabilityError(f"two SHAP logs for {key}: {out[key].run_id}, {lg.run_id}")
        out[key] = lg
    return out


def ordered_units(
    logs: Sequence[LoadedLog],
) -> list[tuple[str, str, str, LoadedLog, Mapping[str, Any]]]:
    """(dataset, mode, model, log, model entry) in the fixed order of datasets, modes, models."""
    idx = index_logs(logs)
    out = []
    for ds in DATASETS:
        for mk in MODE_KEYS:
            lg = idx.get((ds, mk))
            if lg is None:
                continue
            by_model = {m["model"]: m for m in lg.data["models"]}
            for model in MODELS:
                if model in by_model:
                    out.append((ds, mk, model, lg, by_model[model]))
    return out


def _f(x: float | None) -> str:
    return "" if x is None else VALUE_FMT.format(x)


def _rho(x: float | None) -> str:
    return "n/a" if x is None else f"{x:.3f}"


def _gate(lg: LoadedLog) -> str:
    return "PASS" if lg.data["gate"]["passed"] else "MISMATCH"


def summary_rows(logs: Sequence[LoadedLog]) -> list[dict[str, str]]:
    rows = []
    for ds, mk, model, lg, m in ordered_units(logs):
        port = m["port"]
        like = lg.data["features"]["port_like_columns"]
        if port["column"] is None:
            note = NO_PORT + (
                f"; port-derived aggregates ranked as ordinary features: {', '.join(like)}"
                if like
                else ""
            )
        elif not port["in_model_matrix"]:
            note = "port column not selected into the model matrix"
        else:
            note = ""
        rows.append(
            {
                "dataset": ds,
                "mode": mk,
                "model": model,
                "output_space": SPACE_SHORT[m["output_space"]],
                "n_explained": str(m["n_explained"]),
                "n_features": str(m["n_features"]),
                "top5": "; ".join(m["top10"][:5]),
                "port_column": port["column"] or "",
                "port_rank": "" if port["rank"] is None else str(port["rank"]),
                "port_mean_abs_shap": _f(port["mean_abs_shap"]),
                "port_mi_rank": ""
                if port["mi_rank_of_all_pearson_kept"] is None
                else str(port["mi_rank_of_all_pearson_kept"]),
                "port_note": note,
                "spearman_shap_vs_mi": _rho(m["shap_vs_mi"]["spearman"]),
                "spearman_n": str(m["shap_vs_mi"]["n"]),
                "additivity_max_abs_error": f"{m['additivity']['max_abs_error']:.2e}",
                "additivity_ok": str(m["additivity"]["within_tolerance"]),
                "gate": _gate(lg),
                "log": lg.run_id,
            }
        )
    return rows


def _feature_rows(logs: Sequence[LoadedLog], limit: int | None) -> list[dict[str, str]]:
    rows = []
    for ds, mk, model, lg, m in ordered_units(logs):
        names = m["ranking"] if limit is None else m["ranking"][:limit]
        for r, name in enumerate(names, start=1):
            rows.append(
                {
                    "dataset": ds,
                    "mode": mk,
                    "model": model,
                    "output_space": SPACE_SHORT[m["output_space"]],
                    "rank": str(r),
                    "feature": name,
                    "mean_abs_shap": _f(m["mean_abs_shap"][name]),
                    "log": lg.run_id,
                }
            )
    return rows


def top10_rows(logs: Sequence[LoadedLog]) -> list[dict[str, str]]:
    return _feature_rows(logs, 10)


def all_feature_rows(logs: Sequence[LoadedLog]) -> list[dict[str, str]]:
    return _feature_rows(logs, None)


def agreement_rows(logs: Sequence[LoadedLog]) -> list[dict[str, str]]:
    """paper_mode against honest arm U for each dataset and model (descriptive overlap)."""
    idx = index_logs(logs)
    rows = []
    for ds in DATASETS:
        a, b = idx.get((ds, "paper_mode")), idx.get((ds, "honest_U"))
        if a is None or b is None:
            continue
        ma = {m["model"]: m for m in a.data["models"]}
        mb = {m["model"]: m for m in b.data["models"]}
        for model in MODELS:
            if model not in ma or model not in mb:
                continue
            x, y = ma[model], mb[model]
            agree = compare_rankings(x["mean_abs_shap"], y["mean_abs_shap"])
            rows.append(
                {
                    "dataset": ds,
                    "model": model,
                    "output_space": SPACE_SHORT[x["output_space"]],
                    "top5_overlap": str(top_overlap(x["ranking"], y["ranking"], 5)),
                    "top10_overlap": str(top_overlap(x["ranking"], y["ranking"], 10)),
                    "spearman_paper_vs_honest": _rho(agree.spearman),
                    "spearman_n": str(agree.n),
                    "port_rank_paper_mode": ""
                    if x["port"]["rank"] is None
                    else str(x["port"]["rank"]),
                    "port_rank_honest_U": ""
                    if y["port"]["rank"] is None
                    else str(y["port"]["rank"]),
                    "logs": f"{a.run_id}+{b.run_id}",
                }
            )
    return rows


TABLES: dict[str, tuple[tuple[str, ...], Any]] = {
    "shap_summary": (SUMMARY_FIELDS, summary_rows),
    "shap_top10": (TOP10_FIELDS, top10_rows),
    "shap_agreement": (AGREEMENT_FIELDS, agreement_rows),
    "shap_all_features": (ALL_FIELDS, all_feature_rows),
}
KEY_FIELDS = {
    "shap_summary": ("dataset", "mode", "model"),
    "shap_top10": ("dataset", "mode", "model", "rank"),
    "shap_agreement": ("dataset", "model"),
    "shap_all_features": ("dataset", "mode", "model", "rank"),
}
LOG_FIELDS = ("log", "logs")


# --------------------------------------------------------------------------------- provenance
PROVENANCE_FIELDS = ("table", "key", "field", "text", "logs", "sha256")


def provenance_rows(
    tables: Mapping[str, list[dict[str, str]]], logs: Sequence[LoadedLog]
) -> list[dict[str, str]]:
    """One row per printed value: table, row key, field, text, cited log ids and SHA-256s."""
    sha = {lg.run_id: lg.sha256 for lg in logs}
    out = []
    for name, rows in tables.items():
        for row in rows:
            key = "|".join(row[k] for k in KEY_FIELDS[name])
            cited = next(row[f] for f in LOG_FIELDS if f in row).split("+")
            for field, text in row.items():
                if field in LOG_FIELDS or field in KEY_FIELDS[name]:
                    continue
                out.append(
                    {
                        "table": name,
                        "key": key,
                        "field": field,
                        "text": text,
                        "logs": "+".join(cited),
                        "sha256": "+".join(sha[c] for c in cited),
                    }
                )
    return out


def build_tables(logs: Sequence[LoadedLog]) -> dict[str, list[dict[str, str]]]:
    return {name: builder(logs) for name, (_f_, builder) in TABLES.items()}


def verify_shap_provenance(tables_dir: Path, logs_dir: Path) -> int:
    """Re-derive every table from the logs on disk; refuse on any difference.

    Checks, for each table, that the committed CSV equals the re-derived rows, and that each
    provenance row cites existing logs whose file SHA-256 is the cited one and carries the
    re-derived text. Returns the number of provenance rows verified.
    """
    logs = load_shap_logs(logs_dir)
    derived = build_tables(logs)
    for name, (fields, _b) in TABLES.items():
        with (tables_dir / f"{name}.csv").open(newline="", encoding="utf-8") as fh:
            committed = list(csv.DictReader(fh))
        if committed != [{k: r[k] for k in fields} for r in derived[name]]:
            raise TraceabilityError(f"{name}.csv differs from the rows re-derived from the logs")
    expected = provenance_rows(derived, logs)
    with (tables_dir / "shap_provenance.csv").open(newline="", encoding="utf-8") as fh:
        committed_prov = list(csv.DictReader(fh))
    if committed_prov != expected:
        raise TraceabilityError("shap_provenance.csv differs from the re-derived provenance")
    for row in committed_prov:
        for lid, sha in zip(row["logs"].split("+"), row["sha256"].split("+"), strict=True):
            path = logs_dir / f"{lid}.json"
            if not path.is_file() or sha256_bytes(path.read_bytes()) != sha:
                raise TraceabilityError(
                    f"{row['table']} {row['key']}: log {lid} missing or changed"
                )
    return len(committed_prov)


# ------------------------------------------------------------------------------------ rendering
def _md_table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(c.replace("|", "/") for c in r) + " |" for r in rows]
    return out


def _tex_table(caption: str, header: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]:
    from apt_ids.bench.tables import _tex_escape  # noqa: PLC0415

    spec = "l" * len(header)
    out = [r"\begin{table}[ht]\centering\small", rf"\caption{{{_tex_escape(caption)}}}"]
    out += [
        rf"\begin{{tabular}}{{{spec}}}\toprule",
        " & ".join(_tex_escape(h) for h in header) + r" \\\midrule",
    ]
    out += [" & ".join(_tex_escape(c) for c in r) + r" \\" for r in rows]
    out += [r"\bottomrule\end{tabular}", r"\end{table}", ""]
    return out


LEGEND = (
    "Mean |SHAP| of the attack class from `shap.TreeExplainer` on the explained rows of the test "
    "split, in each model's native output space (random_forest: probability; xgboost: log-odds). "
    "The two spaces are never added. `gate` = the re-trained model reproduces the committed run "
    "log exactly. Descriptive only."
)


def render(name: str, rows: list[dict[str, str]]) -> tuple[str, str]:
    """(Markdown, LaTeX) of one table; ``shap_all_features`` has no md / tex form."""
    fields = TABLES[name][0]
    shown = [f for f in fields if f not in LOG_FIELDS]
    body = [[r[f] for f in shown] for r in rows]
    title = {
        "shap_summary": "SHAP summary per unit",
        "shap_top10": "Top-10 features by mean |SHAP| per unit",
        "shap_agreement": "paper_mode against honest arm U: agreement of the SHAP rankings",
    }[name]
    md = [f"# {title}", "", LEGEND, "", *_md_table(shown, body), ""]
    tex = _tex_table(title, shown, body)
    return "\n".join(md), "\n".join(tex)


def write_shap_tables(logs_dir: Path, out_dir: Path) -> list[Path]:
    """Build the SHAP tables from the logs and write csv / md / tex and the provenance CSV."""
    logs = load_shap_logs(logs_dir)
    tables = build_tables(logs)
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name, (fields, _b) in TABLES.items():
        write_csv(out_dir / f"{name}.csv", fields, tables[name])
        written.append(out_dir / f"{name}.csv")
        if name != "shap_all_features":
            md, tex = render(name, tables[name])
            (out_dir / f"{name}.md").write_text(md, "utf-8")
            (out_dir / f"{name}.tex").write_text(tex, "utf-8")
            written += [out_dir / f"{name}.md", out_dir / f"{name}.tex"]
    write_csv(out_dir / "shap_provenance.csv", PROVENANCE_FIELDS, provenance_rows(tables, logs))
    written.append(out_dir / "shap_provenance.csv")
    return written
